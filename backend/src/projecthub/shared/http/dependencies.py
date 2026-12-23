"""Dépendances FastAPI communes : contexte de requête et unité de travail."""

from collections.abc import AsyncIterator

from fastapi import Request

from projecthub.shared.context import RequestContext
from projecthub.shared.http.request_id import get_request_id
from projecthub.shared.uow import UnitOfWork


def get_request_context(request: Request) -> RequestContext:
    context = getattr(request.state, "context", None)
    if context is None:
        context = RequestContext(request_id=get_request_id(request))
        request.state.context = context
    return context


async def get_uow(request: Request) -> AsyncIterator[UnitOfWork]:
    """Unité de travail liée à l'espace du contexte de la requête."""
    context = get_request_context(request)
    async with UnitOfWork(
        request.app.state.session_factory, workspace_id=context.workspace_id
    ) as uow:
        yield uow
