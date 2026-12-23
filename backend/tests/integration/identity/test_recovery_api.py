"""Lien magique et réinitialisation du mot de passe, de bout en bout (issue #6)."""

import re
from datetime import timedelta

PASSWORD = "une phrase de passe solide"
NEW_PASSWORD = "une toute nouvelle phrase"
EMAIL = "thomas@exemple.fr"


def outbox(api):
    return api.app.state.email_sender.outbox


def token_in(message) -> str:
    return re.search(r"token=([A-Za-z0-9_-]+)", message.text).group(1)


def assert_problem(response, status, code):
    assert response.status_code == status, response.text
    assert response.json()["code"] == code


def register(api, email=EMAIL, verify=True):
    api.post(
        "/v1/auth/signup", json={"email": email, "display_name": "Thomas", "password": PASSWORD}
    )
    if verify:
        api.post("/v1/auth/verify-email", json={"token": token_in(outbox(api)[-1])})


def login(api, password=PASSWORD):
    return api.post("/v1/auth/login", json={"email": EMAIL, "password": password})


# Lien magique


def test_magic_link_opens_a_session(api):
    register(api)
    response = api.post("/v1/auth/magic-link", json={"email": EMAIL})
    assert response.status_code == 202
    message = outbox(api)[-1]
    assert "https://app.test/magic-link?token=" in message.text

    confirmed = api.post("/v1/auth/magic-link/confirm", json={"token": token_in(message)})
    assert confirmed.status_code == 200
    assert confirmed.json()["csrf_token"]
    assert api.get("/v1/me").json()["email"] == EMAIL


def test_magic_link_works_once_and_expires_after_15_minutes(api):
    register(api)
    api.post("/v1/auth/magic-link", json={"email": EMAIL})
    token = token_in(outbox(api)[-1])
    api.post("/v1/auth/magic-link/confirm", json={"token": token})
    assert_problem(
        api.post("/v1/auth/magic-link/confirm", json={"token": token}), 400, "invalid_token"
    )

    api.post("/v1/auth/magic-link", json={"email": EMAIL})
    api.app.state.clock.advance(timedelta(minutes=15))
    late = api.post("/v1/auth/magic-link/confirm", json={"token": token_in(outbox(api)[-1])})
    assert_problem(late, 400, "invalid_token")


def test_requests_for_unknown_or_unverified_addresses_look_the_same(api):
    register(api)
    register(api, email="pas-verifie@exemple.fr", verify=False)
    sent_before = len(outbox(api))

    known = api.post("/v1/auth/magic-link", json={"email": EMAIL})
    unknown = api.post("/v1/auth/magic-link", json={"email": "inconnu@exemple.fr"})
    unverified = api.post("/v1/auth/magic-link", json={"email": "pas-verifie@exemple.fr"})

    assert known.json() == unknown.json() == unverified.json()
    assert {known.status_code, unknown.status_code, unverified.status_code} == {202}
    assert len(outbox(api)) == sent_before + 1  # seul le compte vérifié reçoit un lien


def test_a_magic_link_token_cannot_reset_a_password(api):
    register(api)
    api.post("/v1/auth/magic-link", json={"email": EMAIL})
    response = api.post(
        "/v1/auth/password-reset/confirm",
        json={"token": token_in(outbox(api)[-1]), "password": NEW_PASSWORD},
    )
    assert_problem(response, 400, "invalid_token")


# Réinitialisation du mot de passe


def test_password_reset_changes_the_password_and_closes_every_session(api):
    register(api)
    login(api)
    assert api.get("/v1/me").status_code == 200

    api.post("/v1/auth/password-reset", json={"email": EMAIL})
    reset = api.post(
        "/v1/auth/password-reset/confirm",
        json={"token": token_in(outbox(api)[-1]), "password": NEW_PASSWORD},
    )
    assert reset.status_code == 200

    assert_problem(api.get("/v1/me"), 401, "unauthenticated")  # ancienne session révoquée
    assert_problem(login(api), 401, "invalid_credentials")
    assert login(api, password=NEW_PASSWORD).status_code == 200


def test_reset_link_works_once_and_expires_after_one_hour(api):
    register(api)
    api.post("/v1/auth/password-reset", json={"email": EMAIL})
    token = token_in(outbox(api)[-1])
    api.post("/v1/auth/password-reset/confirm", json={"token": token, "password": NEW_PASSWORD})
    again = api.post(
        "/v1/auth/password-reset/confirm", json={"token": token, "password": "encore une autre"}
    )
    assert_problem(again, 400, "invalid_token")

    api.post("/v1/auth/password-reset", json={"email": EMAIL})
    api.app.state.clock.advance(timedelta(hours=1))
    late = api.post(
        "/v1/auth/password-reset/confirm",
        json={"token": token_in(outbox(api)[-1]), "password": NEW_PASSWORD},
    )
    assert_problem(late, 400, "invalid_token")


def test_a_weak_new_password_is_refused_and_the_link_stays_usable(api):
    register(api)
    api.post("/v1/auth/password-reset", json={"email": EMAIL})
    token = token_in(outbox(api)[-1])

    weak = api.post("/v1/auth/password-reset/confirm", json={"token": token, "password": "court"})
    assert_problem(weak, 422, "validation_failed")
    retry = api.post(
        "/v1/auth/password-reset/confirm", json={"token": token, "password": NEW_PASSWORD}
    )
    assert retry.status_code == 200


def test_resetting_an_unverified_account_verifies_its_email(api):
    """Le lien arrive dans la boîte : il prouve que la personne possède l'adresse."""
    register(api, verify=False)
    api.post("/v1/auth/password-reset", json={"email": EMAIL})
    api.post(
        "/v1/auth/password-reset/confirm",
        json={"token": token_in(outbox(api)[-1]), "password": NEW_PASSWORD},
    )
    assert login(api, password=NEW_PASSWORD).status_code == 200


def test_email_requests_are_limited_per_address(api):
    register(api)
    for _ in range(3):
        assert api.post("/v1/auth/password-reset", json={"email": EMAIL}).status_code == 202
    assert_problem(api.post("/v1/auth/password-reset", json={"email": EMAIL}), 429, "rate_limited")
    # Une autre adresse, ou un autre usage, n'est pas concernée.
    assert api.post("/v1/auth/magic-link", json={"email": EMAIL}).status_code == 202
