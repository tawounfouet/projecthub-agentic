"""Règle « au moins un propriétaire » garantie par la base (trigger de contrôle différé).

Ces tests committent vraiment, puisque le contrôle a lieu au commit ; les tables sont vidées
après chaque test.
"""

import asyncio
from collections.abc import AsyncIterator
from datetime import UTC, datetime
from uuid import UUID

import pytest
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, create_async_engine
from sqlalchemy.pool import NullPool

from projecthub.shared.clock import FixedClock
from projecthub.shared.ids import new_id
from projecthub.shared.tenancy import bind_workspace
from projecthub.workspace.domain.errors import InvitationPendingError
from projecthub.workspace.domain.invitation import Invitation
from projecthub.workspace.domain.role import Role
from projecthub.workspace.domain.workspace import Membership, Workspace
from projecthub.workspace.infrastructure.repositories import (
    SqlInvitationRepository,
    SqlMembershipRepository,
    SqlWorkspaceRepository,
    is_owner_rule_violation,
)

CLOCK = FixedClock(datetime(2027, 1, 12, 9, 0, tzinfo=UTC))


@pytest.fixture
async def engine(database_url) -> AsyncIterator[AsyncEngine]:
    engine = create_async_engine(database_url, poolclass=NullPool)
    try:
        yield engine
    finally:
        async with engine.begin() as connection:
            await connection.execute(text('TRUNCATE identity."user" CASCADE'))
        await engine.dispose()


async def new_user(engine: AsyncEngine, name: str) -> UUID:
    user_id = new_id()
    async with engine.begin() as connection:
        await connection.execute(
            text(
                'INSERT INTO identity."user" (id, email, display_name, locale, timezone, '
                "is_active, created_at, updated_at) "
                "VALUES (:id, :email, :name, 'fr-FR', 'Europe/Paris', true, now(), now())"
            ),
            {"id": user_id, "email": f"{name}@exemple.fr", "name": name},
        )
    return user_id


async def create_workspace(engine, owners: list[UUID], members: list[UUID] = ()) -> Workspace:
    async with AsyncSession(engine) as session:
        workspace = Workspace.create(name="WebTech Solutions", created_by=owners[0], clock=CLOCK)
        bind_workspace(session, workspace.id)
        await SqlWorkspaceRepository(session).add(workspace)
        memberships = SqlMembershipRepository(session)
        for user_id in owners:
            await memberships.add(
                Membership.join(
                    workspace_id=workspace.id, user_id=user_id, role=Role.OWNER, clock=CLOCK
                )
            )
        for user_id in members:
            await memberships.add(
                Membership.join(
                    workspace_id=workspace.id, user_id=user_id, role=Role.MEMBER, clock=CLOCK
                )
            )
        await session.commit()
    return workspace


async def change_role(engine, workspace: Workspace, user_id: UUID, role: Role | None) -> None:
    """Change le rôle (ou retire si `role` vaut None) et committe."""
    async with AsyncSession(engine) as session:
        bind_workspace(session, workspace.id)
        memberships = SqlMembershipRepository(session)
        membership = await memberships.get(workspace.id, user_id)
        if role is None:
            await memberships.remove(membership)
        else:
            membership.role = role
            await memberships.save(membership)
        await session.commit()


async def test_a_workspace_is_created_with_its_owner(engine):
    alice = await new_user(engine, "alice")
    workspace = await create_workspace(engine, [alice])

    async with AsyncSession(engine) as session:
        assert (await SqlWorkspaceRepository(session).get_by_slug("webtech-solutions")).id == (
            workspace.id
        )
        [membership] = await SqlMembershipRepository(session).list_for_user(alice)
        assert membership.role is Role.OWNER


async def test_a_workspace_without_owner_cannot_be_committed(engine):
    alice = await new_user(engine, "alice")
    with pytest.raises(IntegrityError):
        async with AsyncSession(engine) as session:
            workspace = Workspace.create(name="Sans propriétaire", created_by=alice, clock=CLOCK)
            await SqlWorkspaceRepository(session).add(workspace)
            await session.commit()


async def test_the_last_owner_can_neither_be_demoted_nor_removed(engine):
    alice = await new_user(engine, "alice")
    bob = await new_user(engine, "bob")
    workspace = await create_workspace(engine, [alice], members=[bob])

    with pytest.raises(IntegrityError):
        await change_role(engine, workspace, alice, Role.ADMIN)
    with pytest.raises(IntegrityError):
        await change_role(engine, workspace, alice, None)


async def test_an_owner_can_step_down_when_another_owner_remains(engine):
    alice = await new_user(engine, "alice")
    bob = await new_user(engine, "bob")
    workspace = await create_workspace(engine, [alice, bob])

    await change_role(engine, workspace, alice, Role.MEMBER)
    await change_role(engine, workspace, alice, None)


async def test_concurrent_demotions_cannot_remove_every_owner(engine):
    """Deux propriétaires, deux transactions simultanées qui rétrogradent chacune l'un d'eux :
    une seule doit réussir."""
    alice = await new_user(engine, "alice")
    bob = await new_user(engine, "bob")
    workspace = await create_workspace(engine, [alice, bob])

    results = await asyncio.gather(
        change_role(engine, workspace, alice, Role.ADMIN),
        change_role(engine, workspace, bob, Role.ADMIN),
        return_exceptions=True,
    )

    failures = [r for r in results if isinstance(r, IntegrityError)]
    assert len(failures) == 1
    assert is_owner_rule_violation(failures[0])  # traduit en 409 last_owner par l'API
    async with AsyncSession(engine) as session:
        members = await SqlMembershipRepository(session).list_for_workspace(workspace.id)
    assert [m.role for m in members].count(Role.OWNER) == 1


async def test_deleting_a_workspace_removes_its_memberships(engine):
    alice = await new_user(engine, "alice")
    workspace = await create_workspace(engine, [alice])
    async with engine.begin() as connection:
        await connection.execute(
            text("DELETE FROM workspace.workspace WHERE id = :id"), {"id": workspace.id}
        )
    async with AsyncSession(engine) as session:
        assert await SqlMembershipRepository(session).list_for_user(alice) == []


async def test_a_user_belongs_at_most_once_to_a_workspace(engine):
    alice = await new_user(engine, "alice")
    workspace = await create_workspace(engine, [alice])
    with pytest.raises(IntegrityError):
        async with AsyncSession(engine) as session:
            bind_workspace(session, workspace.id)
            await SqlMembershipRepository(session).add(
                Membership.join(
                    workspace_id=workspace.id, user_id=alice, role=Role.MEMBER, clock=CLOCK
                )
            )
            await session.commit()


async def test_only_one_pending_invitation_per_email(engine):
    alice = await new_user(engine, "alice")
    workspace = await create_workspace(engine, [alice])

    def invite(email: str, token: str) -> Invitation:
        return Invitation.create(
            workspace_id=workspace.id,
            email=email,
            role=Role.MEMBER,
            invited_by=alice,
            token_hash=token,
            clock=CLOCK,
        )

    async with AsyncSession(engine) as session:
        bind_workspace(session, workspace.id)
        invitations = SqlInvitationRepository(session)
        first = invite("invite@exemple.fr", "a" * 64)
        await invitations.add(first)
        # L'index unique partiel refuse la seconde ; le dépôt la traduit en erreur métier.
        with pytest.raises(InvitationPendingError):
            async with session.begin_nested():
                await invitations.add(invite("INVITE@exemple.fr", "b" * 64))

        first.revoke(CLOCK)
        await invitations.save(first)
        await invitations.add(invite("invite@exemple.fr", "c" * 64))  # possible après révocation
        await session.commit()

        found = await invitations.get_by_token_hash("c" * 64)
        assert found is not None and found.role is Role.MEMBER
