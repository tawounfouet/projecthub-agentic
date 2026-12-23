"""Ports du module identity : ce dont les cas d'usage ont besoin, sans dire comment."""

from collections.abc import Sequence
from datetime import datetime
from typing import Any, Protocol
from uuid import UUID

from projecthub.identity.domain.email import EmailAddress
from projecthub.identity.domain.one_time_token import OneTimeToken
from projecthub.identity.domain.session import Session
from projecthub.identity.domain.user import User


class PasswordHasher(Protocol):
    def hash(self, password: str) -> str: ...
    def verify(self, password_hash: str, password: str) -> bool: ...


class UserRepository(Protocol):
    async def add(self, user: User) -> None: ...
    async def get(self, user_id: UUID) -> User | None: ...
    async def get_by_email(self, email: EmailAddress) -> User | None:
        """Recherche insensible à la casse."""
        ...

    async def save(self, user: User) -> None: ...


class SessionRepository(Protocol):
    async def add(self, session: Session) -> None: ...
    async def revoke_all_for_user(self, user_id: UUID, at: datetime) -> int:
        """Révoque toutes les sessions encore ouvertes d'un utilisateur ; renvoie leur nombre."""
        ...

    async def get_by_token_hash(self, token_hash: str) -> Session | None: ...
    async def save(self, session: Session) -> None: ...


class OneTimeTokenRepository(Protocol):
    async def add(self, token: OneTimeToken) -> None: ...
    async def get_by_token_hash(self, token_hash: str) -> OneTimeToken | None: ...
    async def save(self, token: OneTimeToken) -> None: ...


class WorkspaceSummary(Protocol):
    id: UUID
    name: str
    slug: str
    role: str


class WorkspaceDirectory(Protocol):
    """Espaces d'un utilisateur, fournis par le module workspace et branchés par le point
    d'entrée : identity ne dépend pas de workspace."""

    async def __call__(self, session: Any, user_id: UUID) -> Sequence[WorkspaceSummary]: ...
