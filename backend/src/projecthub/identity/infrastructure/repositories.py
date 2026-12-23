"""Dépôts SQLAlchemy du module identity : traduction entre lignes et entités du domaine."""

from datetime import datetime
from uuid import UUID

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from projecthub.identity.domain.email import EmailAddress
from projecthub.identity.domain.one_time_token import OneTimeToken, TokenPurpose
from projecthub.identity.domain.session import Session
from projecthub.identity.domain.user import User
from projecthub.identity.infrastructure.models import OneTimeTokenRow, SessionRow, UserRow


def _user_from_row(row: UserRow) -> User:
    return User(
        id=row.id,
        email=EmailAddress(row.email),
        display_name=row.display_name,
        password_hash=row.password_hash,
        email_verified_at=row.email_verified_at,
        locale=row.locale,
        timezone=row.timezone,
        is_active=row.is_active,
        last_login_at=row.last_login_at,
        created_at=row.created_at,
        updated_at=row.updated_at,
    )


def _user_values(user: User) -> dict:
    return {
        "id": user.id,
        "email": user.email.value,
        "display_name": user.display_name,
        "password_hash": user.password_hash,
        "email_verified_at": user.email_verified_at,
        "locale": user.locale,
        "timezone": user.timezone,
        "is_active": user.is_active,
        "last_login_at": user.last_login_at,
        "created_at": user.created_at,
        "updated_at": user.updated_at,
    }


class SqlUserRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def add(self, user: User) -> None:
        self._session.add(UserRow(**_user_values(user)))
        await self._session.flush()

    async def get(self, user_id: UUID) -> User | None:
        row = await self._session.get(UserRow, user_id)
        return _user_from_row(row) if row else None

    async def get_many(self, user_ids: list[UUID]) -> list[User]:
        if not user_ids:
            return []
        rows = await self._session.scalars(select(UserRow).where(UserRow.id.in_(user_ids)))
        return [_user_from_row(row) for row in rows]

    async def get_by_email(self, email: EmailAddress) -> User | None:
        # La colonne est en citext : l'égalité ignore la casse.
        row = await self._session.scalar(select(UserRow).where(UserRow.email == email.value))
        return _user_from_row(row) if row else None

    async def save(self, user: User) -> None:
        await self._session.merge(UserRow(**_user_values(user)))
        await self._session.flush()


def _session_from_row(row: SessionRow) -> Session:
    return Session(
        id=row.id,
        user_id=row.user_id,
        token_hash=row.token_hash,
        csrf_token_hash=row.csrf_token_hash,
        created_at=row.created_at,
        expires_at=row.expires_at,
        revoked_at=row.revoked_at,
        ip=row.ip,
        user_agent=row.user_agent,
    )


def _session_values(session: Session) -> dict:
    return {
        "id": session.id,
        "user_id": session.user_id,
        "token_hash": session.token_hash,
        "csrf_token_hash": session.csrf_token_hash,
        "created_at": session.created_at,
        "expires_at": session.expires_at,
        "revoked_at": session.revoked_at,
        "ip": session.ip,
        "user_agent": session.user_agent,
    }


class SqlSessionRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def add(self, session: Session) -> None:
        self._session.add(SessionRow(**_session_values(session)))
        await self._session.flush()

    async def revoke_all_for_user(self, user_id: UUID, at: datetime) -> int:
        result = await self._session.execute(
            update(SessionRow)
            .where(SessionRow.user_id == user_id, SessionRow.revoked_at.is_(None))
            .values(revoked_at=at)
        )
        return result.rowcount or 0

    async def get_by_token_hash(self, token_hash: str) -> Session | None:
        row = await self._session.scalar(
            select(SessionRow).where(SessionRow.token_hash == token_hash)
        )
        return _session_from_row(row) if row else None

    async def save(self, session: Session) -> None:
        await self._session.merge(SessionRow(**_session_values(session)))
        await self._session.flush()


def _token_from_row(row: OneTimeTokenRow) -> OneTimeToken:
    return OneTimeToken(
        id=row.id,
        user_id=row.user_id,
        purpose=TokenPurpose(row.purpose),
        token_hash=row.token_hash,
        expires_at=row.expires_at,
        used_at=row.used_at,
        pending_password_hash=row.pending_password_hash,
    )


def _token_values(token: OneTimeToken) -> dict:
    return {
        "id": token.id,
        "user_id": token.user_id,
        "purpose": token.purpose.value,
        "token_hash": token.token_hash,
        "expires_at": token.expires_at,
        "used_at": token.used_at,
        "pending_password_hash": token.pending_password_hash,
    }


class SqlOneTimeTokenRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def add(self, token: OneTimeToken) -> None:
        self._session.add(OneTimeTokenRow(**_token_values(token)))
        await self._session.flush()

    async def get_by_token_hash(self, token_hash: str) -> OneTimeToken | None:
        row = await self._session.scalar(
            select(OneTimeTokenRow).where(OneTimeTokenRow.token_hash == token_hash)
        )
        return _token_from_row(row) if row else None

    async def save(self, token: OneTimeToken) -> None:
        await self._session.merge(OneTimeTokenRow(**_token_values(token)))
        await self._session.flush()
