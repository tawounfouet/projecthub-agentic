"""Contrôle anti-robot (Friendly Captcha) : refusé en cas de doute, jamais accepté sans contrôle."""

import httpx
import pytest
from pydantic import ValidationError

from projecthub.settings import Settings
from projecthub.shared.captcha import FriendlyCaptchaVerifier, NoCaptcha, build_captcha_verifier
from projecthub.shared.errors import CaptchaUnavailableError, ValidationFailedError


def verifier(handler) -> FriendlyCaptchaVerifier:
    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    return FriendlyCaptchaVerifier(
        api_key="cle", sitekey="site", verify_url="https://eu.frcapi.com/verify", client=client
    )


async def test_a_valid_token_passes_and_the_request_carries_the_keys():
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(200, json={"success": True})

    await verifier(handler).verify("jeton")
    assert seen[0].headers["X-API-Key"] == "cle"
    assert b'"sitekey":"site"' in seen[0].content.replace(b" ", b"")


@pytest.mark.parametrize(
    "response",
    [httpx.Response(200, json={"success": False}), httpx.Response(400, json={})],
    ids=["refuse", "jeton-invalide"],
)
async def test_a_refused_token_is_a_validation_error_on_its_field(response):
    with pytest.raises(ValidationFailedError) as error:
        await verifier(lambda _: response).verify("jeton")
    assert error.value.field_name == "captcha_token"


async def test_a_missing_token_is_refused_without_calling_the_provider():
    def handler(_: httpx.Request) -> httpx.Response:
        raise AssertionError("appel inattendu")

    with pytest.raises(ValidationFailedError):
        await verifier(handler).verify(None)


@pytest.mark.parametrize(
    "handler",
    [
        lambda _: httpx.Response(500),
        lambda _: httpx.Response(200, content=b"pas du json"),
        lambda _: httpx.Response(200, json={"autre": 1}),
    ],
    ids=["erreur-fournisseur", "json-invalide", "format-inattendu"],
)
async def test_a_provider_problem_refuses_the_request(handler):
    with pytest.raises(CaptchaUnavailableError) as error:
        await verifier(handler).verify("jeton")
    assert error.value.extra["retry_after"] == 30


async def test_an_unreachable_provider_refuses_the_request():
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("injoignable", request=request)

    with pytest.raises(CaptchaUnavailableError):
        await verifier(handler).verify("jeton")


def test_the_captcha_is_required_in_recette_and_production():
    for environment in ("recette", "production"):
        with pytest.raises(ValidationError, match="CAPTCHA"):
            Settings(environment=environment, _env_file=None)
    settings = Settings(
        environment="recette",
        captcha_api_key="cle",
        captcha_sitekey="site",
        captcha_verify_url="https://eu.frcapi.com/api/v2/captcha/siteverify",
        _env_file=None,
    )
    assert settings.captcha_enabled and settings.captcha_endpoint == "eu"
    assert isinstance(build_captcha_verifier(settings), FriendlyCaptchaVerifier)


def test_no_captcha_in_dev_tests_and_previews():
    for environment in ("dev", "test", "preview"):
        settings = Settings(environment=environment, _env_file=None)
        assert isinstance(build_captcha_verifier(settings), NoCaptcha)
