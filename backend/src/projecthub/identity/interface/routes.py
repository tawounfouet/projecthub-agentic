"""Routes HTTP du module identity : /v1/auth (interfaces, section 3.1)."""

import logging
from functools import lru_cache
from typing import Annotated

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, Field

from projecthub.identity.application.signup import SignUpCommand, sign_up, verify_email
from projecthub.identity.infrastructure.password_hasher import Argon2PasswordHasher
from projecthub.identity.infrastructure.repositories import (
    SqlOneTimeTokenRepository,
    SqlUserRepository,
)
from projecthub.shared.http.dependencies import get_uow
from projecthub.shared.uow import UnitOfWork

logger = logging.getLogger("projecthub.identity")

Uow = Annotated[UnitOfWork, Depends(get_uow)]

router = APIRouter(prefix="/v1/auth", tags=["comptes"])


@lru_cache
def password_hasher() -> Argon2PasswordHasher:
    return Argon2PasswordHasher()


class SignUpBody(BaseModel):
    email: str = Field(max_length=320, examples=["thomas@exemple.fr"])
    display_name: str = Field(max_length=120, examples=["Thomas Awounfouet"])
    password: str = Field(max_length=256)


class VerifyEmailBody(BaseModel):
    token: str = Field(max_length=256)


class StatusResponse(BaseModel):
    status: str
    detail: str


@router.post("/signup", status_code=202, response_model=StatusResponse)
async def signup(body: SignUpBody, request: Request, uow: Uow) -> StatusResponse:
    """Inscription. Réponse identique que l'adresse soit libre ou non (pas d'énumération)."""
    state = request.app.state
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
