"""Interface publique du module identity.

Seul fichier que les autres modules ont le droit d'importer (ADR-001). Les fonctions y prennent
et rendent des objets de transfert, jamais des entités du domaine.

Usage dans une route d'un autre module :

    from projecthub.identity.api import AuthenticatedUser, require_user

    @router.get("/v1/workspaces")
    async def list_workspaces(user: Annotated[AuthenticatedUser, Depends(require_user)]): ...
"""

from collections.abc import Iterable
from dataclasses import dataclass
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from projecthub.identity.infrastructure.repositories import SqlUserRepository
from projecthub.identity.interface.auth import CurrentSession


@dataclass(frozen=True, slots=True)
class AuthenticatedUser:
    id: UUID
    email: str
    display_name: str


async def require_user(current: CurrentSession) -> AuthenticatedUser:
    """Dépendance FastAPI : utilisateur connecté (401 sinon, 403 csrf_failed si une requête
    qui modifie n'a pas de jeton CSRF valide)."""
    user, _ = current
    return AuthenticatedUser(id=user.id, email=user.email.value, display_name=user.display_name)


@dataclass(frozen=True, slots=True)
class UserSummary:
    id: UUID
    email: str
    display_name: str


async def get_user_summaries(
    session: AsyncSession, user_ids: Iterable[UUID]
) -> dict[UUID, UserSummary]:
    """Nom et adresse de plusieurs utilisateurs, dans la transaction de l'appelant."""
    users = await SqlUserRepository(session).get_many(list(set(user_ids)))
    return {
        u.id: UserSummary(id=u.id, email=u.email.value, display_name=u.display_name) for u in users
    }


__all__ = ["AuthenticatedUser", "UserSummary", "get_user_summaries", "require_user"]
