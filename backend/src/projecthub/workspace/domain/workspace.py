"""Espace de travail, appartenances et règle « au moins un propriétaire »."""

import re
import unicodedata
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from projecthub.shared.clock import Clock
from projecthub.shared.ids import new_id
from projecthub.workspace.domain.errors import (
    InvalidSlugError,
    InvalidWorkspaceNameError,
    LastOwnerError,
)
from projecthub.workspace.domain.role import Role

NAME_MAX_LENGTH = 80
SLUG_PATTERN = re.compile(r"^[a-z0-9](?:[a-z0-9-]{1,46}[a-z0-9])$")


def slugify(name: str) -> str:
    """« WebTech Solutions » devient « webtech-solutions »."""
    ascii_name = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode()
    slug = re.sub(r"[^a-z0-9]+", "-", ascii_name.lower()).strip("-")
    return slug[:48].strip("-")


def check_slug(slug: str) -> str:
    if not SLUG_PATTERN.fullmatch(slug):
        raise InvalidSlugError(
            "L'identifiant doit faire de 3 à 48 caractères : minuscules, chiffres et tirets, "
            "sans tiret au début ni à la fin."
        )
    return slug


def _clean_name(name: str) -> str:
    cleaned = " ".join(name.split())
    if not cleaned or len(cleaned) > NAME_MAX_LENGTH:
        raise InvalidWorkspaceNameError(
            f"Le nom doit contenir entre 1 et {NAME_MAX_LENGTH} caractères."
        )
    return cleaned


@dataclass(slots=True)
class Workspace:
    id: UUID
    name: str
    slug: str
    created_by: UUID
    created_at: datetime
    updated_at: datetime
    version: int = 1

    @classmethod
    def create(
        cls, *, name: str, created_by: UUID, clock: Clock, slug: str | None = None
    ) -> "Workspace":
        cleaned = _clean_name(name)
        now = clock.now()
        return cls(
            id=new_id(),
            name=cleaned,
            slug=check_slug(slug if slug is not None else slugify(cleaned)),
            created_by=created_by,
            created_at=now,
            updated_at=now,
        )

    def rename(self, name: str, clock: Clock) -> None:
        cleaned = _clean_name(name)
        if cleaned == self.name:
            return
        self.name = cleaned
        self.updated_at = clock.now()
        self.version += 1


@dataclass(slots=True)
class Membership:
    id: UUID
    workspace_id: UUID
    user_id: UUID
    role: Role
    joined_at: datetime
    version: int = 1

    @classmethod
    def join(cls, *, workspace_id: UUID, user_id: UUID, role: Role, clock: Clock) -> "Membership":
        return cls(
            id=new_id(),
            workspace_id=workspace_id,
            user_id=user_id,
            role=role,
            joined_at=clock.now(),
        )

    def change_role(self, role: Role) -> None:
        """Change le rôle ; la règle du dernier propriétaire se vérifie avant, avec
        `check_owner_remains`, sur les appartenances verrouillées de l'espace."""
        if role is self.role:
            return
        self.role = role
        self.version += 1


def check_owner_remains(
    members: Iterable[Membership], target: Membership, new_role: Role | None
) -> None:
    """Invariant de N0 : un espace garde toujours au moins un propriétaire.

    `new_role=None` signifie que `target` quitte l'espace. Le trigger de la base applique la même
    règle, sous verrou, pour les cas concurrents.
    """
    if target.role is not Role.OWNER or new_role is Role.OWNER:
        return
    other_owners = [m for m in members if m.role is Role.OWNER and m.id != target.id]
    if not other_owners:
        raise LastOwnerError(
            "Promouvez d'abord un autre membre propriétaire.", user_id=str(target.user_id)
        )
