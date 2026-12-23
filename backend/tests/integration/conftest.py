"""Tests d'intégration contre un vrai PostgreSQL.

Une base de test est recréée et migrée une fois par session ; chaque test s'exécute dans une
transaction annulée à la fin. Sans PostgreSQL joignable, ces tests sont ignorés, sauf si
PROJECTHUB_REQUIRE_DB=1 (en CI), où ils échouent.
"""

from collections.abc import AsyncIterator, Iterator
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.exc import OperationalError
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.pool import NullPool

from projecthub.settings import Settings

BACKEND_DIR = Path(__file__).resolve().parents[2]


def alembic_config(url: str) -> Config:
    config = Config(str(BACKEND_DIR / "alembic.ini"))
    config.set_main_option("script_location", str(BACKEND_DIR / "alembic"))
    config.set_main_option("sqlalchemy.url", url.replace("%", "%%"))
    config.attributes["configure_logger"] = False
    return config


def _test_database_url(settings: Settings) -> str:
    if settings.test_database_url:
        return settings.test_database_url
    url = make_url(settings.database_url)
    return url.set(database=f"{url.database}_test").render_as_string(hide_password=False)


def _recreate_database(url: str) -> None:
    target = make_url(url)
    admin_url = target.set(database="postgres")
    engine = create_engine(admin_url, isolation_level="AUTOCOMMIT", poolclass=NullPool)
    try:
        with engine.connect() as connection:
            connection.execute(text(f'DROP DATABASE IF EXISTS "{target.database}" WITH (FORCE)'))
            connection.execute(text(f'CREATE DATABASE "{target.database}"'))
    finally:
        engine.dispose()


@pytest.fixture(scope="session")
def database_url() -> Iterator[str]:
    settings = Settings()
    url = _test_database_url(settings)
    try:
        _recreate_database(url)
    except OperationalError as exc:
        if settings.require_db:
            raise
        pytest.skip(f"PostgreSQL indisponible, tests d'intégration ignorés : {exc.orig}")
    command.upgrade(alembic_config(url), "head")
    yield url


@pytest.fixture
async def db_session(database_url: str) -> AsyncIterator[AsyncSession]:
    """Session dans une transaction annulée à la fin du test ; les commits deviennent des
    points de sauvegarde, pour que le code testé puisse committer normalement."""
    engine = create_async_engine(database_url, poolclass=NullPool)
    async with engine.connect() as connection:
        transaction = await connection.begin()
        session = AsyncSession(
            bind=connection,
            join_transaction_mode="create_savepoint",
            expire_on_commit=False,
        )
        try:
            yield session
        finally:
            await session.close()
            await transaction.rollback()
    await engine.dispose()


@pytest.fixture
def api(database_url: str) -> Iterator[TestClient]:
    """Client HTTP sur une application reliée à la base de test, avec horloge figée et
    e-mails en mémoire. Ces tests committent vraiment : les tables sont vidées après chaque test."""
    from datetime import UTC, datetime

    from projecthub.entrypoints.web import create_app
    from projecthub.shared.clock import FixedClock

    settings = Settings(
        database_url=database_url, environment="test", app_base_url="https://app.test"
    )
    app = create_app(settings)
    app.state.clock = FixedClock(datetime(2027, 1, 12, 9, 0, tzinfo=UTC))
    try:
        with TestClient(app, raise_server_exceptions=False) as client:
            yield client
    finally:
        engine = create_engine(database_url, poolclass=NullPool)
        try:
            with engine.begin() as connection:
                connection.execute(text('TRUNCATE identity."user", shared.idempotency_key CASCADE'))
        finally:
            engine.dispose()
