"""Contrôle anti-robot (Friendly Captcha), repris de LearnHub.

Exigé en recette et en production sur les formulaires publics qui envoient un e-mail à une adresse
saisie par un visiteur : inscription, lien magique, mot de passe oublié. En cas de panne du
fournisseur, la demande est refusée (`503 captcha_unavailable`), jamais acceptée sans contrôle.
"""

import logging
from typing import Protocol

import httpx

from projecthub.settings import Settings
from projecthub.shared.errors import CaptchaUnavailableError, ValidationFailedError

logger = logging.getLogger("projecthub.captcha")

FIELD = "captcha_token"
RETRY_AFTER_SECONDS = 30


class CaptchaVerifier(Protocol):
    async def verify(self, token: str | None) -> None:
        """Ne renvoie rien si le contrôle est passé ; lève une erreur sinon."""
        ...


def _failed(message: str) -> ValidationFailedError:
    return ValidationFailedError(message, field=FIELD)


def _unavailable() -> CaptchaUnavailableError:
    return CaptchaUnavailableError(
        "Le contrôle anti-robot est momentanément indisponible. Réessayez dans un instant.",
        retry_after=RETRY_AFTER_SECONDS,
    )


class NoCaptcha:
    """Développement, tests, aperçus : pas de contrôle."""

    async def verify(self, token: str | None) -> None:
        return None


class FriendlyCaptchaVerifier:
    def __init__(
        self,
        *,
        api_key: str,
        sitekey: str,
        verify_url: str,
        client: httpx.AsyncClient | None = None,
    ) -> None:
        self._api_key = api_key
        self._sitekey = sitekey
        self._verify_url = verify_url
        self._client = client or httpx.AsyncClient(timeout=5)

    async def verify(self, token: str | None) -> None:
        if not token:
            raise _failed("Merci de valider le contrôle anti-robot.")
        try:
            response = await self._client.post(
                self._verify_url,
                headers={"X-API-Key": self._api_key},
                json={"response": token, "sitekey": self._sitekey},
            )
        except httpx.RequestError:
            logger.warning("Friendly Captcha injoignable : demande refusée.")
            raise _unavailable() from None

        if response.status_code == 200:
            try:
                result = response.json()
            except ValueError:
                logger.error("Friendly Captcha : réponse JSON invalide.")
                raise _unavailable() from None
            if not isinstance(result, dict) or not isinstance(result.get("success"), bool):
                logger.error("Friendly Captcha : format de réponse inattendu.")
                raise _unavailable()
            if result["success"]:
                return
            raise _failed("Le contrôle anti-robot a échoué. Réessayez.")
        # 400 : jeton refusé. Toute autre erreur vient du fournisseur, pas du visiteur.
        if response.status_code == 400:
            raise _failed("Le contrôle anti-robot a échoué. Réessayez.")
        logger.warning("Friendly Captcha : HTTP %s, demande refusée.", response.status_code)
        raise _unavailable()


def build_captcha_verifier(settings: Settings) -> CaptchaVerifier:
    if not settings.captcha_enabled:
        return NoCaptcha()
    assert settings.captcha_api_key is not None and settings.captcha_sitekey is not None
    return FriendlyCaptchaVerifier(
        api_key=settings.captcha_api_key.get_secret_value(),
        sitekey=settings.captcha_sitekey,
        verify_url=settings.captcha_verify_url,
    )
