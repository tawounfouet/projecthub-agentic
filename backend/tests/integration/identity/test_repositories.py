from datetime import UTC, datetime

import pytest
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from projecthub.identity.domain.email import EmailAddress
from projecthub.identity.domain.one_time_token import OneTimeToken, TokenPurpose
from projecthub.identity.domain.session import Session
from projecthub.identity.domain.tokens import issue_token
from projecthub.identity.domain.user import User
from projecthub.identity.infrastructure.repositories import (
    SqlOneTimeTokenRepository,
    SqlSessionRepository,
    SqlUserRepository,
)
from projecthub.shared.clock import FixedClock

CLOCK = FixedClock(datetime(2027, 1, 12, 9, 0, tzinfo=UTC))


def new_user(email: str = "thomas@exemple.fr") -> User:
    return User.register(
        email=EmailAddress(email), display_name="Thomas", password_hash="hash", clock=CLOCK
    )


async def test_user_round_trip(db_session):
    users = SqlUserRepository(db_session)
    user = new_user()
    await users.add(user)

    loaded = await users.get(user.id)
    assert loaded == user


async def test_get_by_email_ignores_case(db_session):
    users = SqlUserRepository(db_session)
    user = new_user("Thomas@Exemple.fr")
    await users.add(user)

    loaded = await users.get_by_email(EmailAddress("THOMAS@exemple.FR"))
    assert loaded is not None
    assert loaded.id == user.id
    assert loaded.email.value == "Thomas@Exemple.fr"


async def test_email_is_unique_without_regard_to_case(db_session):
    """Invariant N0 : A@x.fr puis a@x.fr est refusé."""
    users = SqlUserRepository(db_session)
    await users.add(new_user("A@exemple.fr"))
    with pytest.raises(IntegrityError):
        await users.add(new_user("a@exemple.fr"))


async def test_save_persists_changes(db_session):
    users = SqlUserRepository(db_session)
    user = new_user()
    await users.add(user)

    user.verify_email(CLOCK)
    user.rename("Thomas A.", CLOCK)
    await users.save(user)
    db_session.expunge_all()

    loaded = await users.get(user.id)
    assert loaded is not None
    assert loaded.is_email_verified
    assert loaded.display_name == "Thomas A."


async def test_session_is_found_by_token_hash_and_only_the_hash_is_stored(db_session):
    users = SqlUserRepository(db_session)
    sessions = SqlSessionRepository(db_session)
    user = new_user()
    await users.add(user)
    issued = issue_token()
    session = Session.open(
        user_id=user.id, token_hash=issued.hash, csrf_token_hash="c" * 64, clock=CLOCK
    )
    await sessions.add(session)

    assert await sessions.get_by_token_hash(issued.hash) == session
    stored = await db_session.scalar(
        text("SELECT count(*) FROM identity.session WHERE token_hash = :plain"),
        {"plain": issued.plain},
    )
    assert stored == 0


async def test_consumed_token_is_saved(db_session):
    users = SqlUserRepository(db_session)
    tokens = SqlOneTimeTokenRepository(db_session)
    user = new_user()
    await users.add(user)
    issued = issue_token()
    token = OneTimeToken.issue(
        user_id=user.id, purpose=TokenPurpose.VERIFY_EMAIL, token_hash=issued.hash, clock=CLOCK
    )
    await tokens.add(token)

    token.consume(TokenPurpose.VERIFY_EMAIL, CLOCK)
    await tokens.save(token)
    db_session.expunge_all()

    loaded = await tokens.get_by_token_hash(issued.hash)
    assert loaded is not None
    assert loaded.used_at is not None


async def test_unknown_purpose_is_refused_by_the_database(db_session):
    user = new_user()
    await SqlUserRepository(db_session).add(user)
    with pytest.raises(IntegrityError):
        await db_session.execute(
            text(
                "INSERT INTO identity.one_time_token "
                "(id, user_id, purpose, token_hash, expires_at) "
                "VALUES (gen_random_uuid(), :user_id, 'unknown', 'h', now())"
            ),
            {"user_id": user.id},
        )
