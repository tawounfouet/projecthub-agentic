"""Unité de travail : une transaction par commande.

    async with UnitOfWork(session_factory, workspace_id=ctx.workspace_id) as uow:
        users = SqlUserRepository(uow.session)
        ...
        await uow.commit()

Sans `commit()` explicite, ou si une exception sort du bloc, tout est annulé : une commande qui
échoue n'écrit rien. À partir de N2, l'unité de travail écrira aussi les événements de domaine
dans `events.event`, dans la même transaction que l'état (ADR-007).
"""

from types import TracebackType
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from projecthub.shared.tenancy import bind_workspace


class UnitOfWork:
    session: AsyncSession

    def __init__(
        self,
        session_factory: async_sessionmaker[AsyncSession],
        *,
        workspace_id: UUID | None = None,
    ) -> None:
        self._session_factory = session_factory
        self._workspace_id = workspace_id
        self._committed = False

    async def __aenter__(self) -> "UnitOfWork":
        self.session = self._session_factory()
        bind_workspace(self.session, self._workspace_id)
        self._committed = False
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        try:
            if exc_type is not None or not self._committed:
                await self.session.rollback()
        finally:
            await self.session.close()

    async def commit(self) -> None:
        await self.session.commit()
        self._committed = True

    async def rollback(self) -> None:
        await self.session.rollback()
        self._committed = False
