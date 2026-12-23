"""Session de navigateur d'un utilisateur."""

from dataclasses import dataclass
from datetime import datetime, timedelta
from uuid import UUID

from projecthub.shared.clock import Clock
from projecthub.shared.ids import new_id

DEFAULT_SESSION_TTL = timedelta(days=14)


@dataclass(slots=True)
class Session:
    id: UUID
    user_id: UUID
    token_hash: str
    csrf_token_hash: str
    created_at: datetime
    expires_at: datetime
    revoked_at: datetime | None
    ip: str | None
    user_agent: str | None

    @classmethod
    def open(
        cls,
        *,
        user_id: UUID,
        token_hash: str,
        csrf_token_hash: str,
        clock: Clock,
        ttl: timedelta = DEFAULT_SESSION_TTL,
        ip: str | None = None,
        user_agent: str | None = None,
    ) -> "Session":
        now = clock.now()
        return cls(
            id=new_id(),
            user_id=user_id,
            token_hash=token_hash,
            csrf_token_hash=csrf_token_hash,
            created_at=now,
            expires_at=now + ttl,
            revoked_at=None,
            ip=ip,
            user_agent=user_agent,
        )

    def is_valid(self, clock: Clock) -> bool:
        return self.revoked_at is None and clock.now() < self.expires_at

    def revoke(self, clock: Clock) -> None:
        """Idempotent : révoquer une session déjà révoquée garde la première date."""
        if self.revoked_at is None:
            self.revoked_at = clock.now()
