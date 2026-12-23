"""Réglages de l'application.

Lus depuis l'environnement (préfixe PROJECTHUB_) ou un fichier .env (un autre fichier avec
PROJECTHUB_ENV_FILE, par exemple l'environnement de l'API sur une VM pour les migrations).
"""

import os
from functools import lru_cache
from typing import Literal

from pydantic import SecretStr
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

    session_cookie_secure: bool | None = None
    """Cookie de session réservé à HTTPS. Par défaut : vrai partout sauf en dev et en test."""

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
