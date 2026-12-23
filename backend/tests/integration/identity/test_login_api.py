"""Connexion, sessions, déconnexion et /v1/me, de bout en bout (issue #5)."""

import re
from datetime import timedelta

PASSWORD = "une phrase de passe solide"
EMAIL = "thomas@exemple.fr"


def assert_problem(response, status, code):
    assert response.status_code == status, response.text
    assert response.headers["content-type"].startswith("application/problem+json")
    assert response.json()["code"] == code
    return response.json()


def register(api, email=EMAIL, password=PASSWORD, verify=True):
    api.post(
        "/v1/auth/signup", json={"email": email, "display_name": "Thomas", "password": password}
    )
    if verify:
        message = api.app.state.email_sender.outbox[-1]
        token = re.search(r"token=([A-Za-z0-9_-]+)", message.text).group(1)
        api.post("/v1/auth/verify-email", json={"token": token})


def login(api, email=EMAIL, password=PASSWORD):
    return api.post("/v1/auth/login", json={"email": email, "password": password})


def test_login_sets_an_httponly_session_cookie_and_returns_a_csrf_token(api):
    register(api)
    response = login(api)

    assert response.status_code == 200
    body = response.json()
    assert body["user"]["email"] == EMAIL
    assert body["csrf_token"]
    cookies = response.headers.get_list("set-cookie")
    session_cookie = next(c for c in cookies if c.startswith("ph_session="))
    assert "HttpOnly" in session_cookie
    assert "samesite=lax" in session_cookie.lower()
    assert any(c.startswith("ph_csrf=") for c in cookies)


def test_me_returns_the_connected_user(api):
    register(api)
    login(api)
    response = api.get("/v1/me")
    assert response.status_code == 200
    assert response.json()["display_name"] == "Thomas"
    assert response.json()["email_verified"] is True


def test_me_without_session_is_unauthenticated(api):
    assert_problem(api.get("/v1/me"), 401, "unauthenticated")


def test_wrong_password_unknown_email_and_unverified_account_look_the_same(api):
    """Message neutre : il ne révèle ni l'existence du compte ni son état."""
    register(api)
    register(api, email="pas-verifie@exemple.fr", verify=False)

    bodies = [
        assert_problem(login(api, password="mauvais mot de passe"), 401, "invalid_credentials"),
        assert_problem(login(api, email="inconnu@exemple.fr"), 401, "invalid_credentials"),
        assert_problem(login(api, email="pas-verifie@exemple.fr"), 401, "invalid_credentials"),
    ]
    assert len({(b["title"], b.get("detail")) for b in bodies}) == 1


def test_modifying_requests_need_the_csrf_token(api):
    register(api)
    csrf = login(api).json()["csrf_token"]

    assert_problem(api.patch("/v1/me", json={"display_name": "T."}), 403, "csrf_failed")
    assert_problem(
        api.patch("/v1/me", json={"display_name": "T."}, headers={"X-CSRF-Token": "faux"}),
        403,
        "csrf_failed",
    )
    response = api.patch(
        "/v1/me", json={"display_name": "Thomas A."}, headers={"X-CSRF-Token": csrf}
    )
    assert response.status_code == 200
    assert response.json()["display_name"] == "Thomas A."


def test_profile_rejects_an_unknown_timezone(api):
    register(api)
    csrf = login(api).json()["csrf_token"]
    response = api.patch(
        "/v1/me", json={"timezone": "Mars/Olympus"}, headers={"X-CSRF-Token": csrf}
    )
    assert_problem(response, 422, "validation_failed")


def test_logout_revokes_the_session(api):
    register(api)
    csrf = login(api).json()["csrf_token"]
    cookie = api.cookies.get("ph_session")

    assert_problem(api.post("/v1/auth/logout"), 403, "csrf_failed")
    assert api.post("/v1/auth/logout", headers={"X-CSRF-Token": csrf}).status_code == 204

    api.cookies.set("ph_session", cookie)  # rejouer l'ancien cookie ne sert plus à rien
    assert_problem(api.get("/v1/me"), 401, "unauthenticated")


def test_expired_session_is_refused(api):
    register(api)
    login(api)
    api.app.state.clock.advance(timedelta(days=14))
    assert_problem(api.get("/v1/me"), 401, "unauthenticated")


def test_repeated_failures_are_rate_limited_then_released(api):
    register(api)
    for _ in range(5):
        assert_problem(login(api, password="mauvais mot de passe"), 401, "invalid_credentials")

    blocked = login(api)  # même le bon mot de passe est refusé pendant la fenêtre
    assert_problem(blocked, 429, "rate_limited")
    assert int(blocked.headers["Retry-After"]) > 0

    api.app.state.clock.advance(timedelta(minutes=15))
    assert login(api).status_code == 200


def test_a_successful_login_resets_the_failure_count(api):
    register(api)
    for _ in range(4):
        login(api, password="mauvais mot de passe")
    assert login(api).status_code == 200
    for _ in range(4):
        login(api, password="mauvais mot de passe")
    assert login(api).status_code == 200
