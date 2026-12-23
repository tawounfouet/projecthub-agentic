"""Utilisateur : compte d'un humain. Les agents n'ont pas de compte (jetons d'agent, N6)."""

from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from projecthub.identity.domain.email import EmailAddress
from projecthub.identity.domain.errors import InvalidDisplayNameError
from projecthub.shared.clock import Clock
from projecthub.shared.ids import new_id

DISPLAY_NAME_MAX_LENGTH = 120
DEFAULT_LOCALE = "fr-FR"
DEFAULT_TIMEZONE = "Europe/Paris"


def _clean_display_name(name: str) -> str:
    cleaned = " ".join(name.split())
    if not cleaned or len(cleaned) > DISPLAY_NAME_MAX_LENGTH:
        raise InvalidDisplayNameError(
            f"Le nom doit contenir entre 1 et {DISPLAY_NAME_MAX_LENGTH} caractères."
        )
    return cleaned


@dataclass(slots=True)
class User:
    id: UUID
    email: EmailAddress
    display_name: str
    password_hash: str | None
    email_verified_at: datetime | None
    locale: str
    timezone: str
    is_active: bool
    last_login_at: datetime | None
    created_at: datetime
    updated_at: datetime

    @classmethod
    def register(
        cls,
        *,
        email: EmailAddress,
        display_name: str,
        password_hash: str | None,
        clock: Clock,
    ) -> "User":
        """Nouveau compte, e-mail non vérifié. `password_hash` peut être absent (lien magique)."""
        now = clock.now()
        return cls(
            id=new_id(),
            email=email,
            display_name=_clean_display_name(display_name),
            password_hash=password_hash,
            email_verified_at=None,
            locale=DEFAULT_LOCALE,
            timezone=DEFAULT_TIMEZONE,
            is_active=True,
            last_login_at=None,
            created_at=now,
            updated_at=now,
        )

    @property
    def is_email_verified(self) -> bool:
        return self.email_verified_at is not None

    def verify_email(self, clock: Clock) -> None:
        """Idempotent : vérifier deux fois garde la date de la première vérification."""
        if self.email_verified_at is None:
            self.email_verified_at = clock.now()
            self.updated_at = self.email_verified_at

    def set_password_hash(self, password_hash: str, clock: Clock) -> None:
        self.password_hash = password_hash
        self.updated_at = clock.now()

    def rename(self, display_name: str, clock: Clock) -> None:
        self.display_name = _clean_display_name(display_name)
        self.updated_at = clock.now()

    def record_login(self, clock: Clock) -> None:
        self.last_login_at = clock.now()
        self.updated_at = self.last_login_at

    def deactivate(self, clock: Clock) -> None:
        self.is_active = False
        self.updated_at = clock.now()
