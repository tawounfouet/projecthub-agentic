"""Traduction des erreurs en `application/problem+json` (RFC 9457), avec un `code` stable."""

from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from projecthub.settings import get_settings
from projecthub.shared.errors import ProjectHubError, ValidationFailedError
from projecthub.shared.http.request_id import get_request_id

MEDIA_TYPE = "application/problem+json"

# Erreurs levées par le framework lui-même (route inconnue, méthode non permise...).
_HTTP_STATUS_CODES: dict[int, tuple[str, str]] = {
    400: ("bad_request", "Requête invalide"),
    401: ("unauthenticated", "Authentification requise"),
    403: ("forbidden", "Action non autorisée"),
    404: ("not_found", "Ressource introuvable"),
    405: ("method_not_allowed", "Méthode non autorisée"),
    429: ("rate_limited", "Trop de requêtes"),
}


def problem_response(
    request: Request,
    *,
    status: int,
    code: str,
    title: str,
    detail: str | None = None,
    extra: dict[str, Any] | None = None,
) -> JSONResponse:
    body: dict[str, Any] = {
        "type": f"{get_settings().errors_base_url}{code}",
        "title": title,
        "status": status,
        "code": code,
    }
    if detail:
        body["detail"] = detail
    body["instance"] = request.url.path
    body["request_id"] = get_request_id(request)
    if extra:
        body.update(extra)
    return JSONResponse(body, status_code=status, media_type=MEDIA_TYPE)


async def _handle_projecthub_error(request: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, ProjectHubError)
    extra = dict(exc.extra)
    if isinstance(exc, ValidationFailedError) and exc.field_name:
        extra["errors"] = [{"field": exc.field_name, "message": exc.detail or exc.title}]
    response = problem_response(
        request,
        status=exc.status,
        code=exc.code,
        title=exc.title,
        detail=exc.detail,
        extra=extra,
    )
    if "retry_after" in exc.extra:
        response.headers["Retry-After"] = str(exc.extra["retry_after"])
    return response


# Messages en français pour les erreurs de validation les plus courantes (Pydantic les donne en
# anglais). `msg` garde le message d'origine, utile au débogage.
_MESSAGES: dict[str, str] = {
    "missing": "Ce champ est obligatoire.",
    "string_too_short": "Ce champ est trop court.",
    "string_too_long": "Ce champ est trop long.",
    "enum": "Cette valeur n'est pas autorisée.",
    "literal_error": "Cette valeur n'est pas autorisée.",
    "string_type": "Ce champ doit être un texte.",
    "int_parsing": "Ce champ doit être un nombre entier.",
    "uuid_parsing": "Identifiant invalide.",
    "json_invalid": "Le corps de la requête n'est pas un JSON valide.",
}


def _field_error(err: Any) -> dict[str, Any]:
    """`loc` vaut par exemple `["body", "email"]` : le champ est `email`."""
    loc = [str(part) for part in err.get("loc", ())]
    kind = err.get("type", "")
    ctx = err.get("ctx") or {}
    message = _MESSAGES.get(kind, err.get("msg", ""))
    if kind == "string_too_long" and "max_length" in ctx:
        message = f"Au plus {ctx['max_length']} caractères."
    elif kind == "string_too_short" and "min_length" in ctx:
        message = f"Au moins {ctx['min_length']} caractères."
    field = ".".join(loc[1:]) if len(loc) > 1 and loc[0] in {"body", "query", "path"} else None
    return {
        "field": field,
        "message": message,
        "loc": loc,
        "msg": err.get("msg", ""),
        "type": kind,
    }


async def _handle_validation_error(request: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, RequestValidationError)
    errors = [_field_error(err) for err in exc.errors()]
    return problem_response(
        request,
        status=422,
        code="validation_failed",
        title="Données invalides",
        extra={"errors": errors},
    )


async def _handle_http_exception(request: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, StarletteHTTPException)
    code, title = _HTTP_STATUS_CODES.get(exc.status_code, ("http_error", "Erreur HTTP"))
    detail = exc.detail if isinstance(exc.detail, str) and exc.detail != title else None
    return problem_response(request, status=exc.status_code, code=code, title=title, detail=detail)


async def _handle_unexpected(request: Request, exc: Exception) -> JSONResponse:
    return problem_response(request, status=500, code="internal_error", title="Erreur interne")


def install_problem_handlers(app: FastAPI) -> None:
    app.add_exception_handler(ProjectHubError, _handle_projecthub_error)
    app.add_exception_handler(RequestValidationError, _handle_validation_error)
    app.add_exception_handler(StarletteHTTPException, _handle_http_exception)
    app.add_exception_handler(Exception, _handle_unexpected)
