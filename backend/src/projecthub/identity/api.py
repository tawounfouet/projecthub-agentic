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

from projecthub.identity.domain.email import EmailAddress
from projecthub.identity.domain.errors import InvalidEmailError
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


async def find_user_id_by_email(session: AsyncSession, email: str) -> UUID | None:
    """Identifiant du compte qui porte cette adresse (casse ignorée), ou `None`.

    Réservé aux contrôles internes (« déjà membre ? ») : ne jamais renvoyer le résultat tel
    quel à un client, ce serait révéler quelles adresses ont un compte.
    """
    try:
        address = EmailAddress(email)
    except InvalidEmailError:
        return None
    user = await SqlUserRepository(session).get_by_email(address)
    return user.id if user else None


__all__ = [
    "AuthenticatedUser",
    "UserSummary",
    "find_user_id_by_email",
    "get_user_summaries",
    "require_user",
]
