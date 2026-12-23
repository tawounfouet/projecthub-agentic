"""Cas d'usage : connexion, résolution de la session courante, déconnexion, profil."""

from dataclasses import dataclass

from projecthub.identity.application.ports import (
    PasswordHasher,
    SessionRepository,
    UserRepository,
)
from projecthub.identity.domain.email import EmailAddress
from projecthub.identity.domain.errors import InvalidCredentialsError, InvalidEmailError
from projecthub.identity.domain.session import Session
from projecthub.identity.domain.tokens import hash_token, issue_token
from projecthub.identity.domain.user import User
from projecthub.shared.clock import Clock


@dataclass(frozen=True, slots=True)
class LoginResult:
    user: User
    session: Session
    session_token: str
    """À poser dans le cookie de session. Jamais stocké en clair."""
    csrf_token: str
    """À renvoyer par le client dans X-CSRF-Token pour toute requête qui modifie."""


class _TimingGuard:
    """Une empreinte factice, vérifiée quand l'utilisateur n'existe pas, pour que la réponse
    prenne le même temps qu'un vrai mot de passe faux."""

    _dummy_hash: str | None = None

    @classmethod
    def burn(cls, hasher: PasswordHasher) -> None:
        if cls._dummy_hash is None:
            cls._dummy_hash = hasher.hash("mot de passe factice pour égaliser le temps")
        hasher.verify(cls._dummy_hash, "autre chose")


async def login(
    email: str,
    password: str,
    *,
    users: UserRepository,
    sessions: SessionRepository,
    hasher: PasswordHasher,
    clock: Clock,
    ip: str | None = None,
    user_agent: str | None = None,
) -> LoginResult:
    try:
        address = EmailAddress(email)
    except InvalidEmailError:
        _TimingGuard.burn(hasher)
        raise InvalidCredentialsError() from None

    user = await users.get_by_email(address)
    if user is None or user.password_hash is None:
        _TimingGuard.burn(hasher)
        raise InvalidCredentialsError()
    if not hasher.verify(user.password_hash, password):
        raise InvalidCredentialsError()
    if not user.is_active or not user.is_email_verified:
        raise InvalidCredentialsError()

    return await open_session(
        user, users=users, sessions=sessions, clock=clock, ip=ip, user_agent=user_agent
    )


async def open_session(
    user: User,
    *,
    users: UserRepository,
    sessions: SessionRepository,
    clock: Clock,
    ip: str | None = None,
    user_agent: str | None = None,
) -> LoginResult:
    """Ouvre une session pour un utilisateur déjà authentifié (mot de passe ou lien magique)."""
    session_token = issue_token()
    csrf_token = issue_token()
    session = Session.open(
        user_id=user.id,
        token_hash=session_token.hash,
        csrf_token_hash=csrf_token.hash,
        clock=clock,
        ip=ip,
        user_agent=user_agent[:500] if user_agent else None,
    )
    await sessions.add(session)
    user.record_login(clock)
    await users.save(user)
    return LoginResult(
        user=user,
        session=session,
        session_token=session_token.plain,
        csrf_token=csrf_token.plain,
    )


async def resolve_session(
    session_token: str,
    *,
    users: UserRepository,
    sessions: SessionRepository,
    clock: Clock,
) -> tuple[User, Session] | None:
    """Utilisateur et session pour un cookie, ou None si la session n'est plus valable."""
    session = await sessions.get_by_token_hash(hash_token(session_token))
    if session is None or not session.is_valid(clock):
        return None
    user = await users.get(session.user_id)
    if user is None or not user.is_active:
        return None
    return user, session


def csrf_matches(session: Session, csrf_token: str | None) -> bool:
    return bool(csrf_token) and hash_token(csrf_token or "") == session.csrf_token_hash


async def logout(session: Session, *, sessions: SessionRepository, clock: Clock) -> None:
    session.revoke(clock)
    await sessions.save(session)


@dataclass(frozen=True, slots=True)
class ProfileChanges:
    display_name: str | None = None
    locale: str | None = None
    timezone: str | None = None


async def update_profile(
    user: User, changes: ProfileChanges, *, users: UserRepository, clock: Clock
) -> User:
    if changes.display_name is not None:
        user.rename(changes.display_name, clock)
    if changes.locale is not None:
        user.locale = changes.locale
    if changes.timezone is not None:
        user.timezone = changes.timezone
    user.updated_at = clock.now()
    await users.save(user)
    return user
