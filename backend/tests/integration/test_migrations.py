from alembic import command
from sqlalchemy import create_engine, text
from sqlalchemy.pool import NullPool

from tests.integration.conftest import alembic_config

MODULE_SCHEMAS = {"identity", "workspace"}


def _schemas_and_extensions(url: str) -> tuple[set[str], set[str]]:
    engine = create_engine(url, poolclass=NullPool)
    try:
        with engine.connect() as connection:
            schemas = set(
                connection.scalars(text("SELECT schema_name FROM information_schema.schemata"))
            )
            extensions = set(connection.scalars(text("SELECT extname FROM pg_extension")))
    finally:
        engine.dispose()
    return schemas, extensions


def test_head_creates_module_schemas_and_citext(database_url):
    schemas, extensions = _schemas_and_extensions(database_url)
    assert schemas >= MODULE_SCHEMAS
    assert "citext" in extensions


def test_downgrade_to_base_then_upgrade_to_head(database_url):
    config = alembic_config(database_url)

    command.downgrade(config, "base")
    schemas, extensions = _schemas_and_extensions(database_url)
    assert not (schemas & MODULE_SCHEMAS)
    assert "citext" not in extensions

    command.upgrade(config, "head")
    schemas, extensions = _schemas_and_extensions(database_url)
    assert schemas >= MODULE_SCHEMAS
    assert "citext" in extensions
