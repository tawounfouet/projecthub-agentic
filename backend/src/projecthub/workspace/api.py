"""Interface publique du module workspace (interfaces, section 4.2).

Seul fichier que les autres modules ont le droit d'importer (ADR-001). Les fonctions y prennent
et rendent des objets de transfert, jamais des entités du domaine.

Dans une route d'un autre module, sous `/v1/workspaces/{ws}/...` :

    @router.get("/{ws}/projects")
    async def list_projects(scope: CurrentWorkspace) -> ...:
        require_role(scope.role, "member")
        ...  # scope.uow est déjà lié à l'espace : le filtre par espace est automatique
"""

from dataclasses import dataclass
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from projecthub.shared.context import RequestContext
from projecthub.shared.errors import ForbiddenError
from projecthub.workspace.application import workspaces as _use_cases
from projecthub.workspace.domain.role import Role
from projecthub.workspace.infrastructure.repositories import SqlMembershipRepository
from projecthub.workspace.interface.dependencies import CurrentWorkspace, WorkspaceScope


@dataclass(frozen=True, slots=True)
class MembershipDTO:
    workspace_id: UUID
    user_id: UUID
    role: str


async def get_membership(
    session: AsyncSession, workspace_id: UUID, user_id: UUID
) -> MembershipDTO | None:
    """Appartenance d'un utilisateur à un espace, dans la transaction de l'appelant."""
    membership = await SqlMembershipRepository(session).get(workspace_id, user_id)
    if membership is None:
        return None
    return MembershipDTO(
        workspace_id=membership.workspace_id,
        user_id=membership.user_id,
        role=membership.role.value,
    )


def require_role(ctx: RequestContext | WorkspaceScope | str, minimum: str) -> None:
    """`403 forbidden` si le rôle courant est inférieur à `minimum`.

    Accepte le contexte de la requête, la portée d'espace ou directement le rôle.
    """
    role = ctx if isinstance(ctx, str) else ctx.role
    if role is None:
        raise ForbiddenError("Cette action se fait dans un espace de travail.")
    _use_cases.require_role(Role(role), Role(minimum))


__all__ = [
    "CurrentWorkspace",
    "MembershipDTO",
    "WorkspaceScope",
    "get_membership",
    "require_role",
]
