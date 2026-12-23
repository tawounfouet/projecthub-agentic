"""Pagination par curseur commune à toutes les listes (interfaces, section 2).

Réponse : `{ "data": [...], "next_cursor": "..." }`. Le curseur est opaque pour le client : il
encode les valeurs de tri du dernier élément renvoyé.
"""

import base64
import binascii
import json
from dataclasses import dataclass
from typing import Annotated, Any

from fastapi import Query
from pydantic import BaseModel

from projecthub.shared.errors import ValidationFailedError

DEFAULT_LIMIT = 50
MAX_LIMIT = 200


class Page[T](BaseModel):
    data: list[T]
    next_cursor: str | None = None


@dataclass(frozen=True, slots=True)
class PageRequest:
    limit: int
    cursor: dict[str, Any] | None


def encode_cursor(values: dict[str, Any]) -> str:
    raw = json.dumps(values, separators=(",", ":"), sort_keys=True, default=str)
    return base64.urlsafe_b64encode(raw.encode()).decode().rstrip("=")


def decode_cursor(cursor: str) -> dict[str, Any]:
    try:
        padded = cursor + "=" * (-len(cursor) % 4)
        values = json.loads(base64.urlsafe_b64decode(padded.encode()))
    except (binascii.Error, ValueError, UnicodeDecodeError) as exc:
        raise ValidationFailedError("Curseur de pagination invalide.") from exc
    if not isinstance(values, dict):
        raise ValidationFailedError("Curseur de pagination invalide.")
    return values


def page_request(
    limit: Annotated[int, Query(ge=1, le=MAX_LIMIT)] = DEFAULT_LIMIT,
    cursor: Annotated[str | None, Query()] = None,
) -> PageRequest:
    """Dépendance FastAPI : `?limit=50&cursor=...`."""
    return PageRequest(limit=limit, cursor=decode_cursor(cursor) if cursor else None)
