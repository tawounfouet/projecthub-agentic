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

    database_url: str = "postgresql+psycopg://projecthub:projecthub@localhost:5432/projecthub"
    """Base principale. Pilote psycopg 3, utilisé en mode asynchrone par l'application."""
    database_echo: bool = False
    """Affiche les requêtes SQL dans les journaux (dev uniquement)."""
    test_database_url: str | None = None
    """Base des tests d'intégration ; par défaut, la base principale suffixée par _test."""
    require_db: bool = False
    """En CI : les tests d'intégration échouent au lieu d'être ignorés si PostgreSQL manque."""


@lru_cache
def get_settings() -> Settings:
    return Settings()
