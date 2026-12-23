"""Jeton à usage unique : vérification d'e-mail, réinitialisation, lien magique."""

from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import StrEnum
from uuid import UUID

from projecthub.identity.domain.errors import InvalidTokenError
from projecthub.shared.clock import Clock
from projecthub.shared.ids import new_id


class TokenPurpose(StrEnum):
    VERIFY_EMAIL = "verify_email"
    RESET_PASSWORD = "reset_password"
    MAGIC_LINK = "magic_link"


DEFAULT_TTL: dict[TokenPurpose, timedelta] = {
    TokenPurpose.VERIFY_EMAIL: timedelta(days=2),
    TokenPurpose.RESET_PASSWORD: timedelta(hours=1),
    TokenPurpose.MAGIC_LINK: timedelta(minutes=15),
}


@dataclass(slots=True)
class OneTimeToken:
    id: UUID
    user_id: UUID
    purpose: TokenPurpose
    token_hash: str
    expires_at: datetime
    used_at: datetime | None
    pending_password_hash: str | None = None
    """Inscription : le mot de passe choisi avec ce lien, appliqué seulement à sa
    vérification. Empêche qu'un tiers fixe le mot de passe d'une adresse qu'il ne possède pas."""

    @classmethod
    def issue(
        cls,
        *,
        user_id: UUID,
        purpose: TokenPurpose,
        token_hash: str,
        clock: Clock,
        ttl: timedelta | None = None,
        pending_password_hash: str | None = None,
    ) -> "OneTimeToken":
        return cls(
            id=new_id(),
            user_id=user_id,
            purpose=purpose,
            token_hash=token_hash,
            expires_at=clock.now() + (ttl or DEFAULT_TTL[purpose]),
            used_at=None,
            pending_password_hash=pending_password_hash,
        )

    def consume(self, purpose: TokenPurpose, clock: Clock) -> None:
        """Invariant : un jeton ne sert qu'une fois, pour son usage, et pas après expiration."""
        now = clock.now()
        if self.purpose is not purpose or self.used_at is not None or now >= self.expires_at:
            raise InvalidTokenError()
        self.used_at = now
