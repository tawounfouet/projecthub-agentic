"""Authentification des requêtes par cookie de session, et protection CSRF.

- Cookie `ph_session` : `HttpOnly`, `SameSite=Lax`, `Secure` hors dev et test. Il contient un
  jeton aléatoire dont seule l'empreinte est en base.
- Jeton CSRF : remis à la connexion (corps de la réponse et cookie lisible `ph_csrf`) ; toute
  requête qui modifie (POST, PUT, PATCH, DELETE) doit le renvoyer dans `X-CSRF-Token`.
"""

from dataclasses import replace
from typing import Annotated

from fastapi import Depends, Request, Response

from projecthub.identity.application.sessions import csrf_matches, resolve_session
from projecthub.identity.domain.errors import CsrfError
from projecthub.identity.domain.session import Session
from projecthub.identity.domain.user import User
from projecthub.identity.infrastructure.repositories import SqlSessionRepository, SqlUserRepository
from projecthub.shared.errors import UnauthenticatedError
from projecthub.shared.http.dependencies import get_request_context, get_uow
from projecthub.shared.uow import UnitOfWork

SESSION_COOKIE = "ph_session"
CSRF_COOKIE = "ph_csrf"
CSRF_HEADER = "X-CSRF-Token"
SAFE_METHODS = frozenset({"GET", "HEAD", "OPTIONS"})

Uow = Annotated[UnitOfWork, Depends(get_uow)]


async def current_session(request: Request, uow: Uow) -> tuple[User, Session]:
    token = request.cookies.get(SESSION_COOKIE)
    if not token:
        raise UnauthenticatedError()
    resolved = await resolve_session(
        token,
        users=SqlUserRepository(uow.session),
        sessions=SqlSessionRepository(uow.session),
        clock=request.app.state.clock,
    )
    if resolved is None:
        raise UnauthenticatedError("Session expirée ou révoquée : reconnectez-vous.")
    user, session = resolved
    if request.method not in SAFE_METHODS and not csrf_matches(
        session, request.headers.get(CSRF_HEADER)
    ):
        raise CsrfError()
    request.state.context = replace(get_request_context(request), user_id=user.id)
    return user, session


CurrentSession = Annotated[tuple[User, Session], Depends(current_session)]


def set_auth_cookies(
    response: Response, *, session_token: str, csrf_token: str, max_age: int, secure: bool
) -> None:
    response.set_cookie(
        SESSION_COOKIE,
        session_token,
        max_age=max_age,
        httponly=True,
        secure=secure,
        samesite="lax",
        path="/",
    )
    response.set_cookie(
        CSRF_COOKIE, csrf_token, max_age=max_age, httponly=False, secure=secure, samesite="lax"
    )


def clear_auth_cookies(response: Response, *, secure: bool) -> None:
    response.delete_cookie(SESSION_COOKIE, path="/", secure=secure, httponly=True, samesite="lax")
    response.delete_cookie(CSRF_COOKIE, path="/", secure=secure, samesite="lax")
