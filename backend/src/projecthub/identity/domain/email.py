"""Adresse e-mail : objet valeur."""

from dataclasses import dataclass

from projecthub.identity.domain.errors import InvalidEmailError

MAX_LENGTH = 320


@dataclass(frozen=True, slots=True)
class EmailAddress:
    """Adresse telle que saisie (espaces retirés). La casse est conservée pour l'affichage ;
    l'unicité et les recherches ignorent la casse (colonne `citext`, et `normalized` ici)."""

    value: str

    def __post_init__(self) -> None:
        cleaned = self.value.strip()
        object.__setattr__(self, "value", cleaned)
        local, sep, domain = cleaned.rpartition("@")
        if (
            not sep
            or not local
            or "." not in domain
            or domain.startswith(".")
            or domain.endswith(".")
            or len(cleaned) > MAX_LENGTH
            or any(char.isspace() for char in cleaned)
        ):
            raise InvalidEmailError(f"« {cleaned} » n'est pas une adresse e-mail valide.")

    @property
    def normalized(self) -> str:
        return self.value.casefold()

    def __str__(self) -> str:
        return self.value
