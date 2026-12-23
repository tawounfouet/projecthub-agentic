"""Routes HTTP du module identity : /v1/auth et /v1/me (interfaces, section 3.1)."""

import logging
from functools import lru_cache
from typing import Annotated, Literal
from uuid import UUID
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from fastapi import APIRouter, BackgroundTasks, Depends, Request, Response
from pydantic import BaseModel, Field, field_validator

from projecthub.identity.application.ports import WorkspaceDirectory
from projecthub.identity.application.recovery import (
    confirm_magic_link,
    confirm_password_reset,
    request_magic_link,
    request_password_reset,
)
from projecthub.identity.application.sessions import (
    LoginResult,
    ProfileChanges,
    login,
    logout,
    update_profile,
)
from projecthub.identity.application.signup import SignUpCommand, sign_up, verify_email
from projecthub.identity.domain.errors import InvalidCredentialsError
from projecthub.identity.domain.session import DEFAULT_SESSION_TTL
from projecthub.identity.domain.user import User
from projecthub.identity.infrastructure.password_hasher import Argon2PasswordHasher
from projecthub.identity.infrastructure.repositories import (
    SqlOneTimeTokenRepository,
    SqlSessionRepository,
    SqlUserRepository,
)
from projecthub.identity.interface.auth import (
    CurrentSession,
    clear_auth_cookies,
    set_auth_cookies,
)
from projecthub.shared.http.dependencies import get_uow
from projecthub.shared.uow import UnitOfWork

logger = logging.getLogger("projecthub.identity")

Uow = Annotated[UnitOfWork, Depends(get_uow)]

router = APIRouter(prefix="/v1/auth", tags=["comptes"])
me_router = APIRouter(prefix="/v1/me", tags=["comptes"])


@lru_cache
def password_hasher() -> Argon2PasswordHasher:
    return Argon2PasswordHasher()


class SignUpBody(BaseModel):
    email: str = Field(max_length=320, examples=["thomas@exemple.fr"])
    display_name: str = Field(max_length=120, examples=["Thomas Awounfouet"])
    password: str = Field(max_length=256)
    captcha_token: str | None = Field(
        default=None,
        max_length=4096,
        description="Jeton anti-robot (recette et production, voir GET /v1/auth/captcha)",
    )


class VerifyEmailBody(BaseModel):
    token: str = Field(max_length=256)


class StatusResponse(BaseModel):
    status: str
    detail: str


class CaptchaConfig(BaseModel):
    """Réglages publics du widget anti-robot ; `sitekey` nul : pas de contrôle."""

    sitekey: str | None
    endpoint: Literal["eu", "global"]


@router.get("/captcha", response_model=CaptchaConfig)
async def captcha_config(request: Request) -> CaptchaConfig:
    """Clé de site (publique) du widget : un même build du front sert la recette et la production,
    la clé vient donc de l'API plutôt que du build."""
    settings = request.app.state.settings
    return CaptchaConfig(
        sitekey=settings.captcha_sitekey if settings.captcha_enabled else None,
        endpoint=settings.captcha_endpoint,
    )


@router.post("/signup", status_code=202, response_model=StatusResponse)
async def signup(body: SignUpBody, request: Request, uow: Uow) -> StatusResponse:
    """Inscription. Réponse identique que l'adresse soit libre ou non (pas d'énumération)."""
    state = request.app.state
    await state.captcha_verifier.verify(body.captcha_token)
    outcome = await sign_up(
        SignUpCommand(email=body.email, display_name=body.display_name, password=body.password),
        users=SqlUserRepository(uow.session),
        tokens=SqlOneTimeTokenRepository(uow.session),
        hasher=password_hasher(),
        clock=state.clock,
        app_base_url=state.settings.app_base_url,
    )
    await uow.commit()
    try:
        await state.email_sender.send(outcome.email)
    except Exception:
        # Le compte est enregistré ; une nouvelle inscription renverra le lien.
        logger.exception("Échec de l'envoi de l'e-mail d'inscription")
    return StatusResponse(
        status="verification_sent",
        detail="Si cette adresse peut être utilisée, un e-mail vient d'y être envoyé.",
    )


@router.post("/verify-email", response_model=StatusResponse)
async def verify(body: VerifyEmailBody, request: Request, uow: Uow) -> StatusResponse:
    await verify_email(
        body.token,
        users=SqlUserRepository(uow.session),
        tokens=SqlOneTimeTokenRepository(uow.session),
        clock=request.app.state.clock,
    )
    await uow.commit()
    return StatusResponse(status="verified", detail="Adresse e-mail confirmée.")


class LoginBody(BaseModel):
    email: str = Field(max_length=320)
    password: str = Field(max_length=256)


class UserOut(BaseModel):
    id: UUID
    email: str
    display_name: str
    locale: str
    timezone: str
    email_verified: bool

    @classmethod
    def of(cls, user: User) -> "UserOut":
        return cls(
            id=user.id,
            email=user.email.value,
            display_name=user.display_name,
            locale=user.locale,
            timezone=user.timezone,
            email_verified=user.is_email_verified,
        )


class MeWorkspace(BaseModel):
    id: UUID
    name: str
    slug: str
    role: str


class MeResponse(UserOut):
    """L'utilisateur courant et ses espaces (interfaces, section 3.1)."""

    workspaces: list[MeWorkspace]


async def _me(user: User, request: Request, uow: UnitOfWork) -> MeResponse:
    """Les espaces viennent du module workspace, branché par le point d'entrée
    (`app.state.workspace_directory`) : identity n'importe pas workspace (ADR-001)."""
    directory: WorkspaceDirectory | None = getattr(request.app.state, "workspace_directory", None)
    workspaces = await directory(uow.session, user.id) if directory else []
    return MeResponse(
        **UserOut.of(user).model_dump(),
        workspaces=[
            MeWorkspace(id=w.id, name=w.name, slug=w.slug, role=w.role) for w in workspaces
        ],
    )


class LoginResponse(BaseModel):
    user: UserOut
    csrf_token: str


def _limiter_key(request: Request, email: str) -> str:
    client = request.client.host if request.client else "inconnu"
    return f"{email.strip().casefold()}|{client}"


@router.post("/login", response_model=LoginResponse)
async def login_route(
    body: LoginBody, request: Request, response: Response, uow: Uow
) -> LoginResponse:
    state = request.app.state
    key = _limiter_key(request, body.email)
    state.login_limiter.check(key)
    try:
        result = await login(
            body.email,
            body.password,
            users=SqlUserRepository(uow.session),
            sessions=SqlSessionRepository(uow.session),
            hasher=password_hasher(),
            clock=state.clock,
            ip=request.client.host if request.client else None,
            user_agent=request.headers.get("user-agent"),
        )
    except InvalidCredentialsError:
        state.login_limiter.record_failure(key)
        raise
    await uow.commit()
    state.login_limiter.reset(key)
    return _start_session(response, result, request)


def _start_session(response: Response, result: LoginResult, request: Request) -> LoginResponse:
    set_auth_cookies(
        response,
        session_token=result.session_token,
        csrf_token=result.csrf_token,
        max_age=int(DEFAULT_SESSION_TTL.total_seconds()),
        secure=request.app.state.settings.effective_session_cookie_secure,
    )
    return LoginResponse(user=UserOut.of(result.user), csrf_token=result.csrf_token)


@router.post("/logout", status_code=204)
async def logout_route(
    current: CurrentSession, request: Request, response: Response, uow: Uow
) -> Response:
    _, session = current
    await logout(session, sessions=SqlSessionRepository(uow.session), clock=request.app.state.clock)
    await uow.commit()
    response.status_code = 204
    clear_auth_cookies(response, secure=request.app.state.settings.effective_session_cookie_secure)
    return response


class ProfileBody(BaseModel):
    display_name: str | None = Field(default=None, max_length=120)
    locale: str | None = Field(default=None, pattern=r"^[a-z]{2}(-[A-Z]{2})?$")
    timezone: str | None = Field(default=None, max_length=64)

    @field_validator("timezone")
    @classmethod
    def _known_timezone(cls, value: str | None) -> str | None:
        if value is None:
            return value
        try:
            ZoneInfo(value)
        except (ZoneInfoNotFoundError, ValueError) as exc:
            raise ValueError("Fuseau horaire inconnu (exemple : Europe/Paris).") from exc
        return value


@me_router.get("", response_model=MeResponse)
async def get_me(current: CurrentSession, request: Request, uow: Uow) -> MeResponse:
    user, _ = current
    return await _me(user, request, uow)


@me_router.patch("", response_model=MeResponse)
async def patch_me(
    body: ProfileBody, current: CurrentSession, request: Request, uow: Uow
) -> MeResponse:
    user, _ = current
    updated = await update_profile(
        user,
        ProfileChanges(display_name=body.display_name, locale=body.locale, timezone=body.timezone),
        users=SqlUserRepository(uow.session),
        clock=request.app.state.clock,
    )
    await uow.commit()
    return await _me(updated, request, uow)


# Lien magique et réinitialisation du mot de passe (issue #6)


class EmailBody(BaseModel):
    email: str = Field(max_length=320)
    captcha_token: str | None = Field(
        default=None,
        max_length=4096,
        description="Jeton anti-robot (recette et production, voir GET /v1/auth/captcha)",
    )


class TokenBody(BaseModel):
    token: str = Field(max_length=256)


class PasswordResetConfirmBody(BaseModel):
    token: str = Field(max_length=256)
    password: str = Field(max_length=256)


SENT_IF_ACCOUNT = "Si un compte correspond à cette adresse, un e-mail vient d'y être envoyé."


def _limit_email_requests(request: Request, purpose: str, email: str) -> None:
    """Au plus quelques e-mails par adresse et par usage, pour qu'on ne puisse pas s'en servir
    pour inonder une boîte. Toutes les demandes comptent, que le compte existe ou non."""
    limiter = request.app.state.email_request_limiter
    key = f"{purpose}|{email.strip().casefold()}"
    limiter.check(key)
    limiter.record_failure(key)


async def _send_later(request: Request, message) -> None:
    try:
        await request.app.state.email_sender.send(message)
    except Exception:
        logger.exception("Échec de l'envoi d'un e-mail")


@router.post("/magic-link", status_code=202, response_model=StatusResponse)
async def magic_link(
    body: EmailBody, request: Request, uow: Uow, background: BackgroundTasks
) -> StatusResponse:
    _limit_email_requests(request, "magic_link", body.email)
    await request.app.state.captcha_verifier.verify(body.captcha_token)
    message = await request_magic_link(
        body.email,
        users=SqlUserRepository(uow.session),
        tokens=SqlOneTimeTokenRepository(uow.session),
        clock=request.app.state.clock,
        app_base_url=request.app.state.settings.app_base_url,
    )
    await uow.commit()
    if message is not None:
        # Envoi après la réponse : le temps de réponse ne dit pas si le compte existe.
        background.add_task(_send_later, request, message)
    return StatusResponse(status="email_sent_if_account", detail=SENT_IF_ACCOUNT)


@router.post("/magic-link/confirm", response_model=LoginResponse)
async def magic_link_confirm(
    body: TokenBody, request: Request, response: Response, uow: Uow
) -> LoginResponse:
    result = await confirm_magic_link(
        body.token,
        users=SqlUserRepository(uow.session),
        tokens=SqlOneTimeTokenRepository(uow.session),
        sessions=SqlSessionRepository(uow.session),
        clock=request.app.state.clock,
        ip=request.client.host if request.client else None,
        user_agent=request.headers.get("user-agent"),
    )
    await uow.commit()
    return _start_session(response, result, request)


@router.post("/password-reset", status_code=202, response_model=StatusResponse)
async def password_reset(
    body: EmailBody, request: Request, uow: Uow, background: BackgroundTasks
) -> StatusResponse:
    _limit_email_requests(request, "reset_password", body.email)
    await request.app.state.captcha_verifier.verify(body.captcha_token)
    message = await request_password_reset(
        body.email,
        users=SqlUserRepository(uow.session),
        tokens=SqlOneTimeTokenRepository(uow.session),
        clock=request.app.state.clock,
        app_base_url=request.app.state.settings.app_base_url,
    )
    await uow.commit()
    if message is not None:
        background.add_task(_send_later, request, message)
    return StatusResponse(status="email_sent_if_account", detail=SENT_IF_ACCOUNT)


@router.post("/password-reset/confirm", response_model=StatusResponse)
async def password_reset_confirm(
    body: PasswordResetConfirmBody, request: Request, uow: Uow
) -> StatusResponse:
    await confirm_password_reset(
        body.token,
        body.password,
        users=SqlUserRepository(uow.session),
        tokens=SqlOneTimeTokenRepository(uow.session),
        sessions=SqlSessionRepository(uow.session),
        hasher=password_hasher(),
        clock=request.app.state.clock,
    )
    await uow.commit()
    return StatusResponse(
        status="password_changed",
        detail="Mot de passe modifié. Toutes vos sessions ont été fermées : reconnectez-vous.",
    )
