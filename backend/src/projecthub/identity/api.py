"""Interface publique du module identity.

Seul fichier que les autres modules ont le droit d'importer (ADR-001). Les fonctions y prennent
et rendent des objets de transfert, jamais des entités du domaine.

Usage dans une route d'un autre module :

    from projecthub.identity.api import AuthenticatedUser, require_user

    @router.get("/v1/workspaces")
    async def list_workspaces(user: Annotated[AuthenticatedUser, Depends(require_user)]): ...
"""

from dataclasses import dataclass
from uuid import UUID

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


__all__ = ["AuthenticatedUser", "require_user"]
