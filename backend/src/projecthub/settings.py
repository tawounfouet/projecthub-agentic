"""Réglages de l'application.

Lus depuis l'environnement (préfixe PROJECTHUB_) ou un fichier .env.
"""

from functools import lru_cache
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict

Environment = Literal["dev", "preview", "recette", "production", "test"]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="PROJECTHUB_", env_file=".env", extra="ignore")

    environment: Environment = "dev"
    log_level: str = "INFO"
    errors_base_url: str = "/errors/"
    """Préfixe du champ `type` des erreurs problem+json (RFC 9457)."""


@lru_cache
def get_settings() -> Settings:
    return Settings()
