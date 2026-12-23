"""Concurrence optimiste : ETag = version de la ressource, If-Match obligatoire sur PATCH.

Interfaces, section 2.1 : sans If-Match, 428 version_required ; version dépassée, 412
version_conflict avec la version courante.
"""

from fastapi import Response

from projecthub.shared.errors import (
    ValidationFailedError,
    VersionConflictError,
    VersionRequiredError,
)


def etag(version: int) -> str:
    return f'"{version}"'


def set_etag(response: Response, version: int) -> None:
    response.headers["ETag"] = etag(version)


def parse_if_match(value: str | None) -> int:
    """Lit `If-Match: "7"` (ou `W/"7"`) et renvoie 7."""
    if value is None or not value.strip():
        raise VersionRequiredError("Ajoutez l'en-tête If-Match avec la version lue (ETag).")
    raw = value.strip()
    if raw.startswith("W/"):
        raw = raw[2:]
    raw = raw.strip('"')
    if not raw.isdigit():
        raise ValidationFailedError(
            'En-tête If-Match invalide : attendu une version, par exemple "7".'
        )
    return int(raw)


def ensure_version(expected: int, current: int) -> None:
    if expected != current:
        raise VersionConflictError(
            "La ressource a été modifiée depuis votre lecture.", current_version=current
        )
