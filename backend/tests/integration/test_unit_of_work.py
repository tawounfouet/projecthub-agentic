"""Une commande qui échoue n'écrit rien ; une commande non validée non plus."""

from collections.abc import AsyncIterator

import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine, async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

from projecthub.shared.db import create_session_factory
from projecthub.shared.tenancy import current_workspace
from projecthub.shared.uow import UnitOfWork

INSERT = text("INSERT INTO shared.uow_probe (value) VALUES (:value)")
COUNT = text("SELECT count(*) FROM shared.uow_probe")


@pytest.fixture
async def engine(database_url) -> AsyncIterator[AsyncEngine]:
    """Ici, pas de transaction englobante : on teste justement les commits."""
    engine = create_async_engine(database_url, poolclass=NullPool)
    async with engine.begin() as connection:
        await connection.execute(text("CREATE TABLE shared.uow_probe (value int)"))
    try:
        yield engine
    finally:
        async with engine.begin() as connection:
            await connection.execute(text("DROP TABLE shared.uow_probe"))
        await engine.dispose()


@pytest.fixture
def session_factory(engine) -> async_sessionmaker:
    return create_session_factory(engine)


async def count(engine: AsyncEngine) -> int:
    async with engine.connect() as connection:
        return await connection.scalar(COUNT)


async def test_commit_persists(engine, session_factory):
    async with UnitOfWork(session_factory) as uow:
        await uow.session.execute(INSERT, {"value": 1})
        await uow.commit()
    assert await count(engine) == 1


async def test_an_error_rolls_everything_back(engine, session_factory):
    with pytest.raises(RuntimeError):
        async with UnitOfWork(session_factory) as uow:
            await uow.session.execute(INSERT, {"value": 1})
            raise RuntimeError("la commande échoue")
    assert await count(engine) == 0


async def test_without_commit_nothing_is_written(engine, session_factory):
    async with UnitOfWork(session_factory) as uow:
        await uow.session.execute(INSERT, {"value": 1})
    assert await count(engine) == 0


async def test_the_session_is_bound_to_the_workspace(session_factory):
    from uuid import UUID

    workspace_id = UUID("0193f6c0-0000-7000-8000-00000000000a")
    async with UnitOfWork(session_factory, workspace_id=workspace_id) as uow:
        assert current_workspace(uow.session) == workspace_id
