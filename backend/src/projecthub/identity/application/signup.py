"""Cas d'usage : inscription et vérification de l'e-mail.

La réponse à une inscription est toujours la même, que l'adresse soit libre ou non : elle ne
doit pas révéler qui a un compte. Ce qui change, c'est l'e-mail envoyé :

- adresse libre : compte créé, e-mail de vérification ;
- compte existant non vérifié : nouvel e-mail de vérification (c'est aussi le moyen de le
  renvoyer) ;
- compte existant vérifié : e-mail « un compte existe déjà » qui propose de se connecter.

Le mot de passe choisi n'est pas posé sur le compte à l'inscription : il voyage avec le lien de
vérification et n'est appliqué que lorsque ce lien est utilisé. Sans cela, un tiers pourrait
créer un compte non vérifié avec l'adresse de quelqu'un d'autre et un mot de passe qu'il connaît,
puis profiter de la vérification faite par le vrai propriétaire (« pré-détournement de compte »).
"""

from dataclasses import dataclass

from projecthub.identity.application.ports import (
    OneTimeTokenRepository,
    PasswordHasher,
    UserRepository,
)
from projecthub.identity.domain.email import EmailAddress
from projecthub.identity.domain.errors import InvalidTokenError
from projecthub.identity.domain.one_time_token import OneTimeToken, TokenPurpose
from projecthub.identity.domain.password import check_password_policy
from projecthub.identity.domain.tokens import hash_token, issue_token
from projecthub.identity.domain.user import User
from projecthub.shared.clock import Clock
from projecthub.shared.email import EmailMessage


@dataclass(frozen=True, slots=True)
class SignUpCommand:
    email: str
    display_name: str
    password: str


@dataclass(frozen=True, slots=True)
class SignUpOutcome:
    """Ce que la route doit faire après le commit : envoyer cet e-mail."""

    email: EmailMessage


def verification_email(to: EmailAddress, token: str, app_base_url: str) -> EmailMessage:
    link = f"{app_base_url}/verify-email?token={token}"
    return EmailMessage(
        to=to.value,
        subject="Confirmez votre adresse e-mail - ProjectHub",
        text=(
            "Bonjour,\n\n"
            "Pour activer votre compte ProjectHub, confirmez votre adresse e-mail :\n"
            f"{link}\n\n"
            "Ce lien est valable 48 heures. Si vous n'êtes pas à l'origine de cette inscription, "
            "ignorez ce message.\n"
        ),
    )


def account_exists_email(to: EmailAddress, app_base_url: str) -> EmailMessage:
    return EmailMessage(
        to=to.value,
        subject="Vous avez déjà un compte - ProjectHub",
        text=(
            "Bonjour,\n\n"
            "Quelqu'un, peut-être vous, a voulu créer un compte ProjectHub avec cette adresse, "
            "qui a déjà un compte.\n"
            f"Pour vous connecter : {app_base_url}/login\n"
            "Mot de passe oublié ? Utilisez « Mot de passe oublié » sur la page de connexion.\n"
        ),
    )


async def sign_up(
    command: SignUpCommand,
    *,
    users: UserRepository,
    tokens: OneTimeTokenRepository,
    hasher: PasswordHasher,
    clock: Clock,
    app_base_url: str,
) -> SignUpOutcome:
    email = EmailAddress(command.email)
    check_password_policy(command.password)

    existing = await users.get_by_email(email)
    # Hacher dans tous les cas : un temps de réponse plus court trahirait un compte existant.
    pending_password_hash = hasher.hash(command.password)
    if existing is not None and existing.is_email_verified:
        return SignUpOutcome(email=account_exists_email(existing.email, app_base_url))

    if existing is None:
        user = User.register(
            email=email, display_name=command.display_name, password_hash=None, clock=clock
        )
        await users.add(user)
    else:
        # Compte non vérifié : on garde le compte et on envoie un nouveau lien, porteur du mot
        # de passe choisi cette fois-ci.
        user = existing

    issued = issue_token()
    await tokens.add(
        OneTimeToken.issue(
            user_id=user.id,
            purpose=TokenPurpose.VERIFY_EMAIL,
            token_hash=issued.hash,
            clock=clock,
            pending_password_hash=pending_password_hash,
        )
    )
    return SignUpOutcome(email=verification_email(user.email, issued.plain, app_base_url))


async def verify_email(
    token: str,
    *,
    users: UserRepository,
    tokens: OneTimeTokenRepository,
    clock: Clock,
) -> User:
    stored = await tokens.get_by_token_hash(hash_token(token))
    if stored is None:
        raise InvalidTokenError()
    stored.consume(TokenPurpose.VERIFY_EMAIL, clock)
    user = await users.get(stored.user_id)
    if user is None:
        raise InvalidTokenError()
    user.verify_email(clock)
    if stored.pending_password_hash is not None:
        user.set_password_hash(stored.pending_password_hash, clock)
    await tokens.save(stored)
    await users.save(user)
    return user
