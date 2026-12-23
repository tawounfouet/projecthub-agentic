"""Réglages de l'application.

Lus depuis l'environnement (préfixe PROJECTHUB_) ou un fichier .env (un autre fichier avec
PROJECTHUB_ENV_FILE, par exemple l'environnement de l'API sur une VM pour les migrations).
"""

import os
from functools import lru_cache
from typing import Literal

from pydantic import SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

Environment = Literal["dev", "preview", "recette", "production", "test"]
EmailBackend = Literal["console", "memory", "resend"]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="PROJECTHUB_",
        env_file=os.environ.get("PROJECTHUB_ENV_FILE", ".env"),
        extra="ignore",
    )

    environment: Environment = "dev"
    log_level: str = "INFO"
    release: str | None = None
    """Version déployée (SHA du commit), inscrite dans l'image par la CI. Exposée par /healthz : le
    déploiement vérifie que c'est bien la version attendue qui répond."""
    errors_base_url: str = "/errors/"
    """Préfixe du champ `type` des erreurs problem+json (RFC 9457)."""

    database_url: str = "postgresql+psycopg://projecthub:projecthub@localhost:5432/projecthub"
    """Base principale. Pilote psycopg 3, utilisé en mode asynchrone par l'application."""
    database_null_pool: bool = False
    """Aucune connexion gardée entre deux requêtes (aperçus Vercel : fonctions éphémères, pooler
    de Neon)."""
    database_echo: bool = False
    """Affiche les requêtes SQL dans les journaux (dev uniquement)."""
    test_database_url: str | None = None
    """Base des tests d'intégration ; par défaut, la base principale suffixée par _test."""
    require_db: bool = False
    """En CI : les tests d'intégration échouent au lieu d'être ignorés si PostgreSQL manque."""

    app_base_url: str = "http://localhost:5173"
    """Adresse du frontend, pour les liens envoyés par e-mail (vérification, invitation...)."""
    email_from: str = "ProjectHub <no-reply@projecthub.invalid>"
    email_backend: EmailBackend | None = None
    """Par défaut : resend si une clé est fournie, memory en test, console sinon."""
    resend_api_key: SecretStr | None = None
    email_redirect_to: str | None = None
    """Aperçus : tous les e-mails partent vers cette boîte de test (destinataire d'origine dans
    l'objet)."""
    email_inline: bool = False
    """E-mail envoyé avant la réponse plutôt qu'après (aperçus : pas de travail après la réponse
    dans une fonction éphémère). Le temps de réponse peut alors révéler si un compte existe :
    réservé aux environnements fermés au public."""

    captcha_api_key: SecretStr | None = None
    """Friendly Captcha (repris de LearnHub) : sans clé, pas de contrôle anti-robot. Exigé en
    recette et en production : l'API refuse alors de démarrer sans clés."""
    captcha_sitekey: str | None = None
    captcha_verify_url: str = "https://global.frcapi.com/api/v2/captcha/siteverify"

    session_cookie_secure: bool | None = None
    """Cookie de session réservé à HTTPS. Par défaut : vrai partout sauf en dev et en test."""

    @property
    def captcha_enabled(self) -> bool:
        return bool(
            self.captcha_api_key
            and self.captcha_api_key.get_secret_value()
            and self.captcha_sitekey
        )

    @property
    def captcha_required(self) -> bool:
        """Recette et production sont ouvertes au public ; pas les aperçus, réservés à l'équipe."""
        return self.environment in ("recette", "production")

    @property
    def captcha_endpoint(self) -> Literal["eu", "global"]:
        return "eu" if "://eu." in self.captcha_verify_url else "global"

    @model_validator(mode="after")
    def _preview_links_follow_the_vercel_address(self) -> "Settings":
        """Aperçu Vercel : sans adresse explicite, les liens des e-mails pointent vers le
        déploiement lui-même."""
        vercel_host = os.environ.get("VERCEL_BRANCH_URL") or os.environ.get("VERCEL_URL")
        explicit = "app_base_url" in self.model_fields_set
        if self.environment == "preview" and vercel_host and not explicit:
            self.app_base_url = f"https://{vercel_host}"
        return self

    @model_validator(mode="after")
    def _captcha_configured_where_required(self) -> "Settings":
        if self.captcha_required and not self.captcha_enabled:
            raise ValueError(
                "PROJECTHUB_CAPTCHA_API_KEY et PROJECTHUB_CAPTCHA_SITEKEY sont obligatoires en "
                "recette et en production."
            )
        return self

    @property
    def effective_session_cookie_secure(self) -> bool:
        if self.session_cookie_secure is not None:
            return self.session_cookie_secure
        return self.environment not in ("dev", "test")

    @property
    def effective_email_backend(self) -> EmailBackend:
        if self.email_backend is not None:
            return self.email_backend
        if self.resend_api_key is not None:
            return "resend"
        return "memory" if self.environment == "test" else "console"


@lru_cache
def get_settings() -> Settings:
    return Settings()
