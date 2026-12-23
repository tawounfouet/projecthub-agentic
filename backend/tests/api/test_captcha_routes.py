"""Le contrôle anti-robot protège l'inscription et les demandes d'e-mail (sans base de données :
le contrôle a lieu avant tout accès à la base)."""

from projecthub.shared.errors import CaptchaUnavailableError, ValidationFailedError


class StrictCaptcha:
    async def verify(self, token: str | None) -> None:
        if token == "panne":
            raise CaptchaUnavailableError("Indisponible.", retry_after=30)
        if token != "ok":
            raise ValidationFailedError("Contrôle refusé.", field="captcha_token")


def test_captcha_config_is_public_and_empty_without_keys(client):
    response = client.get("/v1/auth/captcha")
    assert response.status_code == 200
    assert response.json() == {"sitekey": None, "endpoint": "global"}


def test_signup_and_email_requests_need_a_valid_token(app, client):
    app.state.captcha_verifier = StrictCaptcha()
    requests = [
        ("/v1/auth/signup", {"email": "a@exemple.fr", "display_name": "A", "password": "x" * 12}),
        ("/v1/auth/magic-link", {"email": "a@exemple.fr"}),
        ("/v1/auth/password-reset", {"email": "a@exemple.fr"}),
    ]
    for path, body in requests:
        refused = client.post(path, json=body)
        assert refused.status_code == 422, path
        assert refused.json()["errors"] == [
            {"field": "captcha_token", "message": "Contrôle refusé."}
        ]

        down = client.post(path, json={**body, "captcha_token": "panne"})
        assert down.status_code == 503, path
        assert down.json()["code"] == "captcha_unavailable"
        assert down.headers["Retry-After"] == "30"
