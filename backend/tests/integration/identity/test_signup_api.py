"""Inscription et vérification de l'e-mail, de bout en bout (issue #4)."""

import re
from datetime import timedelta

from sqlalchemy import create_engine, text
from sqlalchemy.pool import NullPool

from projecthub.identity.interface.routes import password_hasher

PASSWORD = "une phrase de passe solide"


def outbox(api):
    return api.app.state.email_sender.outbox


def token_from(message) -> str:
    match = re.search(r"token=([A-Za-z0-9_-]+)", message.text)
    assert match, message.text
    return match.group(1)


def signup(api, email="thomas@exemple.fr", password=PASSWORD, name="Thomas"):
    return api.post(
        "/v1/auth/signup", json={"email": email, "display_name": name, "password": password}
    )


def user_row(database_url, email):
    engine = create_engine(database_url, poolclass=NullPool)
    try:
        with engine.connect() as connection:
            return (
                connection.execute(
                    text('SELECT * FROM identity."user" WHERE email = :email'), {"email": email}
                )
                .mappings()
                .one_or_none()
            )
    finally:
        engine.dispose()


def assert_problem(response, status, code):
    assert response.status_code == status, response.text
    assert response.headers["content-type"].startswith("application/problem+json")
    assert response.json()["code"] == code
    return response.json()


def test_signup_creates_an_unverified_account_and_sends_a_link(api, database_url):
    response = signup(api)

    assert response.status_code == 202
    assert response.json()["status"] == "verification_sent"
    [message] = outbox(api)
    assert message.to == "thomas@exemple.fr"
    assert "https://app.test/verify-email?token=" in message.text

    row = user_row(database_url, "thomas@exemple.fr")
    assert row["email_verified_at"] is None
    assert row["password_hash"] is None  # appliqué seulement à la vérification


def test_verifying_the_link_activates_the_account_and_its_password(api, database_url):
    signup(api)
    response = api.post("/v1/auth/verify-email", json={"token": token_from(outbox(api)[0])})

    assert response.status_code == 200
    assert response.json()["status"] == "verified"
    row = user_row(database_url, "thomas@exemple.fr")
    assert row["email_verified_at"] is not None
    assert password_hasher().verify(row["password_hash"], PASSWORD)


def test_a_link_works_only_once(api):
    signup(api)
    token = token_from(outbox(api)[0])
    api.post("/v1/auth/verify-email", json={"token": token})
    assert_problem(api.post("/v1/auth/verify-email", json={"token": token}), 400, "invalid_token")


def test_an_expired_link_is_refused(api):
    signup(api)
    api.app.state.clock.advance(timedelta(days=2))
    response = api.post("/v1/auth/verify-email", json={"token": token_from(outbox(api)[0])})
    assert_problem(response, 400, "invalid_token")


def test_an_unknown_link_is_refused(api):
    assert_problem(
        api.post("/v1/auth/verify-email", json={"token": "inconnu"}), 400, "invalid_token"
    )


def test_invalid_input_is_a_validation_error_on_its_field(api):
    weak = assert_problem(signup(api, password="court"), 422, "validation_failed")
    assert weak["errors"][0]["field"] == "password"
    bad_email = assert_problem(signup(api, email="pas-une-adresse"), 422, "validation_failed")
    assert bad_email["errors"][0]["field"] == "email"
    assert outbox(api) == []


def test_signing_up_again_before_verifying_resends_a_link(api, database_url):
    signup(api)
    signup(api)
    assert len(outbox(api)) == 2
    assert token_from(outbox(api)[0]) != token_from(outbox(api)[1])


def test_existing_account_gets_the_same_answer_and_a_different_email(api):
    """Pas d'énumération : même réponse HTTP, seul l'e-mail reçu par le titulaire diffère."""
    first = signup(api)
    api.post("/v1/auth/verify-email", json={"token": token_from(outbox(api)[0])})

    second = signup(api, email="THOMAS@exemple.fr")
    assert second.status_code == first.status_code
    assert second.json() == first.json()
    assert "déjà un compte" in outbox(api)[-1].subject
    assert "token=" not in outbox(api)[-1].text


def test_someone_else_cannot_preset_the_password(api, database_url):
    """Pré-détournement : un tiers s'inscrit avec l'adresse de la victime avant elle."""
    signup(api, password="mot de passe du tiers")
    signup(api, password=PASSWORD)  # la vraie titulaire
    own_link = token_from(outbox(api)[1])

    api.post("/v1/auth/verify-email", json={"token": own_link})

    row = user_row(database_url, "thomas@exemple.fr")
    assert password_hasher().verify(row["password_hash"], PASSWORD)
    assert not password_hasher().verify(row["password_hash"], "mot de passe du tiers")
