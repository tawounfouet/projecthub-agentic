"""Invitation à rejoindre un espace, par e-mail, avec un rôle."""

from dataclasses import dataclass
from datetime import datetime, timedelta
from uuid import UUID

from projecthub.shared.clock import Clock
from projecthub.shared.ids import new_id
from projecthub.workspace.domain.errors import InvalidInvitationError, InvitationUnavailableError
from projecthub.workspace.domain.role import INVITABLE_ROLES, Role

DEFAULT_TTL = timedelta(days=7)


def _clean_email(email: str) -> str:
    """Contrôle minimal : la validation complète de l'adresse appartient au module identity,
    au moment où l'invité crée son compte ou se connecte."""
    cleaned = email.strip()
    local, sep, domain = cleaned.rpartition("@")
    if not sep or not local or "." not in domain or len(cleaned) > 320:
        raise InvalidInvitationError(
            f"« {cleaned} » n'est pas une adresse e-mail valide.", field="email"
        )
    return cleaned


@dataclass(slots=True)
class Invitation:
    id: UUID
    workspace_id: UUID
    email: str
    role: Role
    invited_by: UUID
    token_hash: str
    created_at: datetime
    expires_at: datetime
    accepted_at: datetime | None
    revoked_at: datetime | None

    @classmethod
    def create(
        cls,
        *,
        workspace_id: UUID,
        email: str,
        role: Role,
        invited_by: UUID,
        token_hash: str,
        clock: Clock,
        ttl: timedelta = DEFAULT_TTL,
    ) -> "Invitation":
        if role not in INVITABLE_ROLES:
            raise InvalidInvitationError(
                "On n'invite pas directement un propriétaire.", field="role"
            )
        now = clock.now()
        return cls(
            id=new_id(),
            workspace_id=workspace_id,
            email=_clean_email(email),
            role=role,
            invited_by=invited_by,
            token_hash=token_hash,
            created_at=now,
            expires_at=now + ttl,
            accepted_at=None,
            revoked_at=None,
        )

    def addressed_to(self, email: str) -> bool:
        """L'invitation ne vaut que pour l'adresse invitée (casse ignorée) : un lien transféré
        ne fait entrer personne d'autre."""
        return self.email.strip().casefold() == email.strip().casefold()

    def is_expired(self, clock: Clock) -> bool:
        return clock.now() >= self.expires_at

    def is_pending(self, clock: Clock) -> bool:
        return (
            self.accepted_at is None and self.revoked_at is None and clock.now() < self.expires_at
        )

    def accept(self, clock: Clock) -> None:
        """Invariant de N0 : une invitation expirée, révoquée ou déjà acceptée est refusée."""
        if not self.is_pending(clock):
            raise InvitationUnavailableError()
        self.accepted_at = clock.now()

    def close_if_expired(self, clock: Clock) -> bool:
        """Une invitation expirée jamais utilisée est close (révoquée) pour libérer l'adresse :
        l'index unique ne tolère qu'une invitation ouverte par adresse et par espace."""
        if self.accepted_at is None and self.revoked_at is None and self.is_expired(clock):
            self.revoked_at = clock.now()
            return True
        return False

    def revoke(self, clock: Clock) -> None:
        if self.accepted_at is not None:
            raise InvitationUnavailableError("Cette invitation a déjà été acceptée.")
        if self.revoked_at is None:
            self.revoked_at = clock.now()
