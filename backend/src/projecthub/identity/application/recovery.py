"""Cas d'usage : lien magique et réinitialisation du mot de passe.

Les deux demandes répondent toujours de la même façon, que l'adresse ait un compte ou non :
seul le titulaire d'un compte reçoit un e-mail. Les deux confirmations consomment un jeton à
usage unique (invariant de N0).
"""

from projecthub.identity.application.ports import (
    OneTimeTokenRepository,
    PasswordHasher,
    SessionRepository,
    UserRepository,
)
from projecthub.identity.application.sessions import LoginResult, open_session
from projecthub.identity.domain.email import EmailAddress
from projecthub.identity.domain.errors import InvalidEmailError, InvalidTokenError
from projecthub.identity.domain.one_time_token import OneTimeToken, TokenPurpose
from projecthub.identity.domain.password import check_password_policy
from projecthub.identity.domain.tokens import hash_token, issue_token
from projecthub.identity.domain.user import User
from projecthub.shared.clock import Clock
from projecthub.shared.email import EmailMessage


async def _issue_for(
    email: str,
    purpose: TokenPurpose,
    *,
    users: UserRepository,
    tokens: OneTimeTokenRepository,
    clock: Clock,
    require_verified: bool,
) -> tuple[User, str] | None:
    try:
        address = EmailAddress(email)
    except InvalidEmailError:
        return None
    user = await users.get_by_email(address)
    if user is None or not user.is_active or (require_verified and not user.is_email_verified):
        return None
    issued = issue_token()
    await tokens.add(
        OneTimeToken.issue(user_id=user.id, purpose=purpose, token_hash=issued.hash, clock=clock)
    )
    return user, issued.plain


async def _consume(
    token: str,
    purpose: TokenPurpose,
    *,
    users: UserRepository,
    tokens: OneTimeTokenRepository,
    clock: Clock,
) -> User:
    stored = await tokens.get_by_token_hash(hash_token(token))
    if stored is None:
        raise InvalidTokenError()
    stored.consume(purpose, clock)
    user = await users.get(stored.user_id)
    if user is None or not user.is_active:
        raise InvalidTokenError()
    await tokens.save(stored)
    return user


# Lien magique


async def request_magic_link(
    email: str,
    *,
    users: UserRepository,
    tokens: OneTimeTokenRepository,
    clock: Clock,
    app_base_url: str,
) -> EmailMessage | None:
    """Seulement pour un compte vérifié : un compte non vérifié passe par l'inscription."""
    issued = await _issue_for(
        email,
        TokenPurpose.MAGIC_LINK,
        users=users,
        tokens=tokens,
        clock=clock,
        require_verified=True,
    )
    if issued is None:
        return None
    user, token = issued
    return EmailMessage(
        to=user.email.value,
        subject="Votre lien de connexion - ProjectHub",
        text=(
            "Bonjour,\n\n"
            "Voici votre lien de connexion à ProjectHub, valable 15 minutes et une seule fois :\n"
            f"{app_base_url}/magic-link?token={token}\n\n"
            "Si vous n'avez rien demandé, ignorez ce message : personne ne peut se connecter "
            "sans ce lien.\n"
        ),
    )


async def confirm_magic_link(
    token: str,
    *,
    users: UserRepository,
    tokens: OneTimeTokenRepository,
    sessions: SessionRepository,
    clock: Clock,
    ip: str | None = None,
    user_agent: str | None = None,
) -> LoginResult:
    user = await _consume(token, TokenPurpose.MAGIC_LINK, users=users, tokens=tokens, clock=clock)
    return await open_session(
        user, users=users, sessions=sessions, clock=clock, ip=ip, user_agent=user_agent
    )


# Réinitialisation du mot de passe


async def request_password_reset(
    email: str,
    *,
    users: UserRepository,
    tokens: OneTimeTokenRepository,
    clock: Clock,
    app_base_url: str,
) -> EmailMessage | None:
    issued = await _issue_for(
        email,
        TokenPurpose.RESET_PASSWORD,
        users=users,
        tokens=tokens,
        clock=clock,
        require_verified=False,
    )
    if issued is None:
        return None
    user, token = issued
    return EmailMessage(
        to=user.email.value,
        subject="Réinitialiser votre mot de passe - ProjectHub",
        text=(
            "Bonjour,\n\n"
            "Pour choisir un nouveau mot de passe ProjectHub, suivez ce lien, valable 1 heure "
            "et une seule fois :\n"
            f"{app_base_url}/reset-password?token={token}\n\n"
            "Si vous n'avez rien demandé, ignorez ce message : votre mot de passe actuel reste "
            "valable.\n"
        ),
    )


async def confirm_password_reset(
    token: str,
    new_password: str,
    *,
    users: UserRepository,
    tokens: OneTimeTokenRepository,
    sessions: SessionRepository,
    hasher: PasswordHasher,
    clock: Clock,
) -> User:
    """Nouveau mot de passe, et toutes les sessions ouvertes sont révoquées.

    Le lien arrive dans la boîte de l'utilisateur : il prouve qu'il possède l'adresse, qui est
    donc considérée comme vérifiée.
    """
    check_password_policy(new_password)
    user = await _consume(
        token, TokenPurpose.RESET_PASSWORD, users=users, tokens=tokens, clock=clock
    )
    user.set_password_hash(hasher.hash(new_password), clock)
    user.verify_email(clock)
    await users.save(user)
    await sessions.revoke_all_for_user(user.id, clock.now())
    return user
