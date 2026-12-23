"""Cas d'usage du module workspace, avec des dépôts en mémoire (sans base de données)."""

from datetime import UTC, datetime
from uuid import UUID

import pytest

from projecthub.shared.clock import FixedClock
from projecthub.shared.errors import ForbiddenError, NotFoundError, VersionConflictError
from projecthub.workspace.application.workspaces import (
    change_member_role,
    create_workspace,
    remove_member,
    rename_workspace,
)
from projecthub.workspace.domain.errors import LastOwnerError, SlugAlreadyUsedError
from projecthub.workspace.domain.role import Role
from projecthub.workspace.domain.workspace import Membership, Workspace

CLOCK = FixedClock(datetime(2027, 1, 12, 9, 0, tzinfo=UTC))
OWNER = UUID("0193f6b1-0000-7000-8000-000000000001")
ADMIN = UUID("0193f6b1-0000-7000-8000-000000000002")
MEMBER = UUID("0193f6b1-0000-7000-8000-000000000003")


class Workspaces:
    def __init__(self) -> None:
        self.items: dict[UUID, Workspace] = {}

    async def add(self, w):
        self.items[w.id] = w

    async def get(self, workspace_id):
        return self.items.get(workspace_id)

    async def get_by_slug(self, slug):
        return next((w for w in self.items.values() if w.slug == slug), None)

    async def save(self, w):
        self.items[w.id] = w


class Memberships:
    def __init__(self) -> None:
        self.items: dict[UUID, Membership] = {}

    async def add(self, m):
        self.items[m.id] = m

    async def list_for_workspace(self, workspace_id, *, lock=False):
        return [m for m in self.items.values() if m.workspace_id == workspace_id]

    async def save(self, m):
        self.items[m.id] = m

    async def remove(self, m):
        del self.items[m.id]


@pytest.fixture
async def space():
    workspaces, memberships = Workspaces(), Memberships()
    workspace, _ = await create_workspace(
        name="WebTech Solutions",
        slug=None,
        owner_id=OWNER,
        workspaces=workspaces,
        memberships=memberships,
        clock=CLOCK,
    )
    for user, role in ((ADMIN, Role.ADMIN), (MEMBER, Role.MEMBER)):
        await memberships.add(
            Membership.join(workspace_id=workspace.id, user_id=user, role=role, clock=CLOCK)
        )
    return workspace, workspaces, memberships


def role_of(memberships, user):
    return next(m.role for m in memberships.items.values() if m.user_id == user)


async def test_the_creator_becomes_owner(space):
    workspace, _, memberships = space
    assert workspace.slug == "webtech-solutions"
    assert role_of(memberships, OWNER) is Role.OWNER


async def test_a_slug_cannot_be_taken_twice(space):
    _, workspaces, memberships = space
    with pytest.raises(SlugAlreadyUsedError):
        await create_workspace(
            name="Autre",
            slug="webtech-solutions",
            owner_id=ADMIN,
            workspaces=workspaces,
            memberships=memberships,
            clock=CLOCK,
        )


async def test_renaming_needs_admin_and_the_current_version(space):
    workspace, workspaces, _ = space
    with pytest.raises(ForbiddenError):
        await rename_workspace(
            workspace, Role.MEMBER, "X", expected_version=1, workspaces=workspaces, clock=CLOCK
        )
    with pytest.raises(VersionConflictError):
        await rename_workspace(
            workspace, Role.ADMIN, "X", expected_version=7, workspaces=workspaces, clock=CLOCK
        )
    renamed = await rename_workspace(
        workspace,
        Role.ADMIN,
        "WebTech Forge",
        expected_version=1,
        workspaces=workspaces,
        clock=CLOCK,
    )
    assert renamed.version == 2


@pytest.mark.parametrize(
    ("target", "new_role"),
    [(OWNER, Role.ADMIN), (MEMBER, Role.OWNER)],
    ids=["retrograder-un-proprietaire", "nommer-un-proprietaire"],
)
async def test_only_owners_touch_ownership(space, target, new_role):
    workspace, _, memberships = space
    with pytest.raises(ForbiddenError):
        await change_member_role(
            workspace.id,
            Role.ADMIN,
            target,
            new_role,
            expected_version=1,
            memberships=memberships,
        )


async def test_admins_cannot_remove_an_owner(space):
    workspace, _, memberships = space
    with pytest.raises(ForbiddenError):
        await remove_member(workspace.id, ADMIN, Role.ADMIN, OWNER, memberships=memberships)


async def test_the_last_owner_stays(space):
    workspace, _, memberships = space
    with pytest.raises(LastOwnerError):
        await change_member_role(
            workspace.id,
            Role.OWNER,
            OWNER,
            Role.ADMIN,
            expected_version=1,
            memberships=memberships,
        )
    with pytest.raises(LastOwnerError):
        await remove_member(workspace.id, OWNER, Role.OWNER, OWNER, memberships=memberships)


async def test_an_owner_can_hand_over_ownership(space):
    workspace, _, memberships = space
    await change_member_role(
        workspace.id, Role.OWNER, ADMIN, Role.OWNER, expected_version=1, memberships=memberships
    )
    await change_member_role(
        workspace.id, Role.OWNER, OWNER, Role.MEMBER, expected_version=1, memberships=memberships
    )
    assert role_of(memberships, ADMIN) is Role.OWNER
    assert role_of(memberships, OWNER) is Role.MEMBER


async def test_unknown_member_and_stale_version(space):
    workspace, _, memberships = space
    with pytest.raises(NotFoundError):
        await remove_member(workspace.id, OWNER, Role.OWNER, UUID(int=0), memberships=memberships)
    with pytest.raises(VersionConflictError):
        await change_member_role(
            workspace.id,
            Role.ADMIN,
            MEMBER,
            Role.GUEST,
            expected_version=3,
            memberships=memberships,
        )


@pytest.mark.parametrize("role", [Role.MEMBER, Role.GUEST, Role.ADMIN])
async def test_anyone_can_leave(space, role):
    workspace, _, memberships = space
    leaver = next(m for m in memberships.items.values() if m.user_id == MEMBER)
    leaver.role = role
    await remove_member(workspace.id, MEMBER, role, MEMBER, memberships=memberships)
    assert MEMBER not in {m.user_id for m in memberships.items.values()}


async def test_leaving_does_not_let_a_member_remove_someone_else(space):
    workspace, _, memberships = space
    with pytest.raises(ForbiddenError):
        await remove_member(workspace.id, MEMBER, Role.MEMBER, ADMIN, memberships=memberships)
