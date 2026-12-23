"""Accès à PostgreSQL : moteur asynchrone, fabrique de sessions, base déclarative commune.

Chaque module déclare ses modèles dans son `infrastructure/models.py`, avec son propre schéma
PostgreSQL (`__table_args__ = {"schema": "identity"}`), et les enregistre dans
`projecthub.entrypoints.models` pour qu'Alembic les voie.
"""

from sqlalchemy import MetaData
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker
from sqlalchemy.ext.asyncio import create_async_engine as _create_async_engine
from sqlalchemy.orm import DeclarativeBase
from sqlalchemy.pool import NullPool

# Noms de contraintes stables : indispensables pour des migrations Alembic lisibles et réversibles.
NAMING_CONVENTION = {
    "ix": "ix_%(table_name)s_%(column_0_N_name)s",
    "uq": "uq_%(table_name)s_%(column_0_N_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_N_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}


class Base(DeclarativeBase):
    metadata = MetaData(naming_convention=NAMING_CONVENTION)


def create_engine(url: str, *, echo: bool = False, null_pool: bool = False) -> AsyncEngine:
    """Moteur asynchrone. Ne se connecte qu'à la première requête. `null_pool` : aucune connexion
    gardée entre deux requêtes (fonctions éphémères des aperçus)."""
    if null_pool:
        return _create_async_engine(
            url, echo=echo, poolclass=NullPool, connect_args={"connect_timeout": 5}
        )
    return _create_async_engine(
        url,
        echo=echo,
        pool_pre_ping=True,
        connect_args={"connect_timeout": 5},
    )


def create_session_factory(engine: AsyncEngine) -> async_sessionmaker[AsyncSession]:
    return async_sessionmaker(engine, expire_on_commit=False)


# Enregistre les écouteurs d'isolation par espace sur toutes les sessions (ADR-002).
import projecthub.shared.tenancy  # noqa: E402, F401
