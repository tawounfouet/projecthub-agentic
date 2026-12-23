"""Identifiant de requête : accepté depuis X-Request-Id s'il est sûr, sinon généré.

Il est renvoyé dans la réponse, ajouté aux erreurs, et sera propagé jusqu'aux événements
(`correlation_id`) à partir de N2.
"""

import re
from collections.abc import Awaitable, Callable

from fastapi import Request, Response

from projecthub.shared.ids import new_id

HEADER = "X-Request-Id"
_SAFE = re.compile(r"^[A-Za-z0-9._:-]{1,128}$")


def resolve_request_id(incoming: str | None) -> str:
    if incoming and _SAFE.fullmatch(incoming):
        return incoming
    return f"req_{new_id().hex}"


async def request_id_middleware(
    request: Request, call_next: Callable[[Request], Awaitable[Response]]
) -> Response:
    request_id = resolve_request_id(request.headers.get(HEADER))
    request.state.request_id = request_id
    response = await call_next(request)
    response.headers[HEADER] = request_id
    return response


def get_request_id(request: Request) -> str:
    return getattr(request.state, "request_id", None) or resolve_request_id(None)
