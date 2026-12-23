"""Dépôts SQLAlchemy du module workspace."""

from datetime import datetime
from uuid import UUID

from sqlalchemy import delete, select, tuple_
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from projecthub.shared.tenancy import SKIP_OPTION
from projecthub.workspace.domain.errors import InvitationPendingError, SlugAlreadyUsedError
from projecthub.workspace.domain.invitation import Invitation
from projecthub.workspace.domain.role import Role
from projecthub.workspace.domain.workspace import Membership, Workspace
from projecthub.workspace.infrastructure.models import InvitationRow, MembershipRow, WorkspaceRow

# Requêtes qui doivent pouvoir s'exécuter avant que l'espace courant soit connu : résoudre
# l'appartenance d'un utilisateur, lister ses espaces, trouver une invitation par son jeton.
# Elles filtrent elles-mêmes, explicitement (ADR-002).
CROSS_WORKSPACE = {SKIP_OPTION: True}

SLUG_CONSTRAINT = "uq_workspace_slug"
OWNER_CONSTRAINT = "ck_workspace_has_owner"
PENDING_INVITATION_INDEX = "uq_invitation_pending_email"

# Position dans une liste triée par date d'arrivée : (joined_at, id de l'appartenance).
Position = tuple[datetime, UUID]


def _constraint_name(exc: IntegrityError) -> str | None:
    diag = getattr(exc.orig, "diag", None)
    return getattr(diag, "constraint_name", None)


def is_owner_rule_violation(exc: IntegrityError) -> bool:
    """Le trigger de la migration 0006 a refusé le commit : l'espace n'aurait plus de
    propriétaire."""
    return _constraint_name(exc) == OWNER_CONSTRAINT


def _workspace_values(w: Workspace) -> dict:
    return {
        "id": w.id,
        "name": w.name,
        "slug": w.slug,
        "created_by": w.created_by,
        "created_at": w.created_at,
        "updated_at": w.updated_at,
        "version": w.version,
    }


def _workspace(row: WorkspaceRow) -> Workspace:
    return Workspace(
        id=row.id,
        name=row.name,
        slug=row.slug,
        created_by=row.created_by,
        created_at=row.created_at,
        updated_at=row.updated_at,
        version=row.version,
    )


class SqlWorkspaceRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def add(self, workspace: Workspace) -> None:
        """Deux créations simultanées avec le même slug : la seconde échoue ici, sur l'index
        unique, avec la même erreur que si le slug avait été vu pris avant."""
        self._session.add(WorkspaceRow(**_workspace_values(workspace)))
        try:
            await self._session.flush()
        except IntegrityError as exc:
            if _constraint_name(exc) == SLUG_CONSTRAINT:
                raise SlugAlreadyUsedError(
                    f"« {workspace.slug} » est déjà utilisé.", slug=workspace.slug
                ) from exc
            raise

    async def list_for_user(
        self, user_id: UUID, *, limit: int, after: Position | None = None
    ) -> list[tuple[Workspace, Membership]]:
        """Espaces dont l'utilisateur est membre, dans l'ordre où il les a rejoints."""
        statement = (
            select(WorkspaceRow, MembershipRow)
            .join(MembershipRow, MembershipRow.workspace_id == WorkspaceRow.id)
            .where(MembershipRow.user_id == user_id)
            .order_by(MembershipRow.joined_at, MembershipRow.id)
            .limit(limit)
            .execution_options(**CROSS_WORKSPACE)
        )
        if after is not None:
            statement = statement.where(
                tuple_(MembershipRow.joined_at, MembershipRow.id) > tuple_(*after)
            )
        rows = await self._session.execute(statement)
        return [(_workspace(w), _membership(m)) for w, m in rows]

    async def get(self, workspace_id: UUID) -> Workspace | None:
        row = await self._session.get(WorkspaceRow, workspace_id)
        return _workspace(row) if row else None

    async def get_by_slug(self, slug: str) -> Workspace | None:
        row = await self._session.scalar(select(WorkspaceRow).where(WorkspaceRow.slug == slug))
        return _workspace(row) if row else None

    async def save(self, workspace: Workspace) -> None:
        await self._session.merge(WorkspaceRow(**_workspace_values(workspace)))
        await self._session.flush()


def _membership(row: MembershipRow) -> Membership:
    return Membership(
        id=row.id,
        workspace_id=row.workspace_id,
        user_id=row.user_id,
        role=Role(row.role),
        joined_at=row.joined_at,
        version=row.version,
    )


def _membership_values(m: Membership) -> dict:
    return {
        "id": m.id,
        "workspace_id": m.workspace_id,
        "user_id": m.user_id,
        "role": m.role.value,
        "joined_at": m.joined_at,
        "version": m.version,
    }


class SqlMembershipRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def add(self, membership: Membership) -> None:
        self._session.add(MembershipRow(**_membership_values(membership)))
        await self._session.flush()

    async def get(self, workspace_id: UUID, user_id: UUID) -> Membership | None:
        row = await self._session.scalar(
            select(MembershipRow)
            .where(MembershipRow.workspace_id == workspace_id, MembershipRow.user_id == user_id)
            .execution_options(**CROSS_WORKSPACE)
        )
        return _membership(row) if row else None

    async def list_for_workspace(
        self, workspace_id: UUID, *, lock: bool = False
    ) -> list[Membership]:
        statement = (
            select(MembershipRow)
            .where(MembershipRow.workspace_id == workspace_id)
            .order_by(MembershipRow.joined_at)
            .execution_options(**CROSS_WORKSPACE)
        )
        if lock:
            statement = statement.with_for_update()
        return [_membership(row) for row in await self._session.scalars(statement)]

    async def page_for_workspace(
        self, *, limit: int, after: Position | None = None
    ) -> list[Membership]:
        """Membres de l'espace courant de la session (filtre automatique, ADR-002)."""
        statement = (
            select(MembershipRow).order_by(MembershipRow.joined_at, MembershipRow.id).limit(limit)
        )
        if after is not None:
            statement = statement.where(
                tuple_(MembershipRow.joined_at, MembershipRow.id) > tuple_(*after)
            )
        return [_membership(row) for row in await self._session.scalars(statement)]

    async def list_for_user(self, user_id: UUID) -> list[Membership]:
        rows = await self._session.scalars(
            select(MembershipRow)
            .where(MembershipRow.user_id == user_id)
            .order_by(MembershipRow.joined_at)
            .execution_options(**CROSS_WORKSPACE)
        )
        return [_membership(row) for row in rows]

    async def save(self, membership: Membership) -> None:
        await self._session.merge(MembershipRow(**_membership_values(membership)))
        await self._session.flush()

    async def remove(self, membership: Membership) -> None:
        await self._session.execute(
            delete(MembershipRow)
            .where(MembershipRow.id == membership.id)
            .execution_options(**CROSS_WORKSPACE)
        )


def _invitation(row: InvitationRow) -> Invitation:
    return Invitation(
        id=row.id,
        workspace_id=row.workspace_id,
        email=row.email,
        role=Role(row.role),
        invited_by=row.invited_by,
        token_hash=row.token_hash,
        created_at=row.created_at,
        expires_at=row.expires_at,
        accepted_at=row.accepted_at,
        revoked_at=row.revoked_at,
    )


def _invitation_values(i: Invitation) -> dict:
    return {
        "id": i.id,
        "workspace_id": i.workspace_id,
        "email": i.email,
        "role": i.role.value,
        "invited_by": i.invited_by,
        "token_hash": i.token_hash,
        "created_at": i.created_at,
        "expires_at": i.expires_at,
        "accepted_at": i.accepted_at,
        "revoked_at": i.revoked_at,
    }


class SqlInvitationRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def add(self, invitation: Invitation) -> None:
        """Deux invitations simultanées pour la même adresse : la seconde bute ici sur l'index
        unique partiel, avec la même erreur que si la première avait été vue avant."""
        self._session.add(InvitationRow(**_invitation_values(invitation)))
        try:
            await self._session.flush()
        except IntegrityError as exc:
            if _constraint_name(exc) == PENDING_INVITATION_INDEX:
                raise InvitationPendingError(
                    "Révoquez-la d'abord pour en envoyer une nouvelle.", email=invitation.email
                ) from exc
            raise

    async def get(self, invitation_id: UUID) -> Invitation | None:
        row = await self._session.get(InvitationRow, invitation_id)
        return _invitation(row) if row else None

    async def get_by_token_hash(self, token_hash: str, *, lock: bool = False) -> Invitation | None:
        """Avant d'accepter, l'espace n'est pas encore connu : recherche transverse, par le
        jeton seul. `lock=True` empêche deux acceptations simultanées du même lien."""
        statement = (
            select(InvitationRow)
            .where(InvitationRow.token_hash == token_hash)
            .execution_options(**CROSS_WORKSPACE)
        )
        if lock:
            statement = statement.with_for_update()
        row = await self._session.scalar(statement)
        return _invitation(row) if row else None

    async def get_any(self, invitation_id: UUID, *, lock: bool = False) -> Invitation | None:
        """Par son identifiant, quel que soit l'espace : pour l'invité, qui n'en est pas encore
        membre. L'appelant vérifie que l'invitation lui est adressée."""
        statement = (
            select(InvitationRow)
            .where(InvitationRow.id == invitation_id)
            .execution_options(**CROSS_WORKSPACE)
        )
        if lock:
            statement = statement.with_for_update()
        row = await self._session.scalar(statement)
        return _invitation(row) if row else None

    async def pending_for_email(
        self, email: str, *, now: datetime, limit: int = 50
    ) -> list[tuple[Invitation, Workspace]]:
        """Invitations en attente adressées à cette adresse, tous espaces confondus (écran E02).
        Transverse par nature : l'invité n'est membre d'aucun de ces espaces."""
        rows = await self._session.execute(
            select(InvitationRow, WorkspaceRow)
            .join(WorkspaceRow, WorkspaceRow.id == InvitationRow.workspace_id)
            .where(
                InvitationRow.email == email,
                InvitationRow.accepted_at.is_(None),
                InvitationRow.revoked_at.is_(None),
                InvitationRow.expires_at > now,
            )
            .order_by(InvitationRow.created_at, InvitationRow.id)
            .limit(limit)
            .execution_options(**CROSS_WORKSPACE)
        )
        return [(_invitation(i), _workspace(w)) for i, w in rows]

    async def open_for_email(self, email: str) -> Invitation | None:
        """Invitation ni acceptée ni révoquée (éventuellement expirée) pour cette adresse, dans
        l'espace courant. Verrouillée jusqu'à la fin de la transaction."""
        row = await self._session.scalar(
            select(InvitationRow)
            .where(
                InvitationRow.email == email,
                InvitationRow.accepted_at.is_(None),
                InvitationRow.revoked_at.is_(None),
            )
            .with_for_update()
        )
        return _invitation(row) if row else None

    async def page_pending(
        self, *, now: datetime, limit: int, after: tuple[datetime, UUID] | None = None
    ) -> list[Invitation]:
        """Invitations en attente de l'espace courant, des plus anciennes aux plus récentes."""
        statement = (
            select(InvitationRow)
            .where(
                InvitationRow.accepted_at.is_(None),
                InvitationRow.revoked_at.is_(None),
                InvitationRow.expires_at > now,
            )
            .order_by(InvitationRow.created_at, InvitationRow.id)
            .limit(limit)
        )
        if after is not None:
            statement = statement.where(
                tuple_(InvitationRow.created_at, InvitationRow.id) > tuple_(*after)
            )
        return [_invitation(row) for row in await self._session.scalars(statement)]

    async def save(self, invitation: Invitation) -> None:
        await self._session.merge(InvitationRow(**_invitation_values(invitation)))
        await self._session.flush()
