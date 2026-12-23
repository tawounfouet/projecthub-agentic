"""Rôles dans un espace de travail, du plus fort au plus faible."""

from enum import StrEnum


class Role(StrEnum):
    OWNER = "owner"
    ADMIN = "admin"
    MEMBER = "member"
    GUEST = "guest"

    @property
    def rank(self) -> int:
        return _RANKS[self]

    def at_least(self, minimum: "Role") -> bool:
        return self.rank >= minimum.rank


_RANKS = {Role.GUEST: 0, Role.MEMBER: 1, Role.ADMIN: 2, Role.OWNER: 3}

INVITABLE_ROLES = frozenset({Role.ADMIN, Role.MEMBER, Role.GUEST})
"""On n'invite pas directement un propriétaire : on l'invite, puis on le promeut."""
