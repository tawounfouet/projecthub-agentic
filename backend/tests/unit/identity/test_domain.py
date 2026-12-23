from datetime import UTC, datetime, timedelta
from uuid import UUID

import pytest

from projecthub.identity.domain.email import EmailAddress
from projecthub.identity.domain.errors import (
    InvalidDisplayNameError,
    InvalidEmailError,
    InvalidTokenError,
)
from projecthub.identity.domain.one_time_token import OneTimeToken, TokenPurpose
from projecthub.identity.domain.session import Session
from projecthub.identity.domain.tokens import hash_token, issue_token
from projecthub.identity.domain.user import User
from projecthub.shared.clock import FixedClock

NOW = datetime(2027, 1, 12, 9, 0, tzinfo=UTC)
USER_ID = UUID("0193f6b1-0000-7000-8000-000000000001")


@pytest.fixture
def clock():
    return FixedClock(NOW)


# Adresse e-mail


def test_email_keeps_its_case_but_compares_without_it():
    email = EmailAddress("  Thomas@Exemple.FR ")
    assert email.value == "Thomas@Exemple.FR"
    assert email.normalized == EmailAddress("thomas@exemple.fr").normalized


@pytest.mark.parametrize(
    "value", ["", "thomas", "@exemple.fr", "thomas@", "thomas@exemple", "tho mas@exemple.fr"]
)
def test_invalid_emails_are_refused(value):
    with pytest.raises(InvalidEmailError):
        EmailAddress(value)


# Utilisateur


def test_register_creates_an_active_unverified_user(clock):
    user = User.register(
        email=EmailAddress("thomas@exemple.fr"),
        display_name="  Thomas   Awounfouet ",
        password_hash="hash",
        clock=clock,
    )
    assert user.id.version == 7
    assert user.display_name == "Thomas Awounfouet"
    assert user.is_active
    assert not user.is_email_verified
    assert user.created_at == user.updated_at == NOW
    assert (user.locale, user.timezone) == ("fr-FR", "Europe/Paris")


@pytest.mark.parametrize("name", ["", "   ", "x" * 121])
def test_display_name_must_be_between_1_and_120_characters(clock, name):
    with pytest.raises(InvalidDisplayNameError):
        User.register(
            email=EmailAddress("a@exemple.fr"), display_name=name, password_hash=None, clock=clock
        )


def test_verify_email_is_idempotent(clock):
    user = User.register(
        email=EmailAddress("a@exemple.fr"), display_name="A", password_hash=None, clock=clock
    )
    user.verify_email(clock)
    clock.advance(timedelta(hours=1))
    user.verify_email(clock)
    assert user.email_verified_at == NOW


# Session


def test_session_is_valid_until_expiry_or_revocation(clock):
    session = Session.open(
        user_id=USER_ID, token_hash="h", csrf_token_hash="c", clock=clock, ttl=timedelta(hours=1)
    )
    assert session.is_valid(clock)
    clock.advance(timedelta(hours=1))
    assert not session.is_valid(clock)


def test_revoked_session_is_invalid_and_keeps_first_revocation_date(clock):
    session = Session.open(user_id=USER_ID, token_hash="h", csrf_token_hash="c", clock=clock)
    session.revoke(clock)
    clock.advance(timedelta(minutes=5))
    session.revoke(clock)
    assert session.revoked_at == NOW
    assert not session.is_valid(clock)


# Jetons à usage unique


def test_issued_token_stores_only_its_hash():
    issued = issue_token()
    assert issued.hash == hash_token(issued.plain)
    assert issued.plain not in issued.hash
    assert len(issued.hash) == 64


def _token(clock, purpose=TokenPurpose.VERIFY_EMAIL):
    return OneTimeToken.issue(user_id=USER_ID, purpose=purpose, token_hash="h", clock=clock)


def test_token_can_be_consumed_once(clock):
    token = _token(clock)
    token.consume(TokenPurpose.VERIFY_EMAIL, clock)
    assert token.used_at == NOW
    with pytest.raises(InvalidTokenError):
        token.consume(TokenPurpose.VERIFY_EMAIL, clock)


def test_expired_token_is_refused(clock):
    token = _token(clock, TokenPurpose.MAGIC_LINK)
    clock.advance(timedelta(minutes=15))
    with pytest.raises(InvalidTokenError):
        token.consume(TokenPurpose.MAGIC_LINK, clock)


def test_token_is_refused_for_another_purpose(clock):
    token = _token(clock, TokenPurpose.RESET_PASSWORD)
    with pytest.raises(InvalidTokenError):
        token.consume(TokenPurpose.MAGIC_LINK, clock)
    assert token.used_at is None
