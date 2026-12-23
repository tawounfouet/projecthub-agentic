"""Processus web : API REST v1 (et, à partir de N4, réception des webhooks)."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from projecthub import __version__
from projecthub.settings import Settings, get_settings
from projecthub.shared.db import create_engine, create_session_factory
from projecthub.shared.http import health
from projecthub.shared.http.problem import install_problem_handlers
from projecthub.shared.http.request_id import request_id_middleware


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        engine = create_engine(settings.database_url, echo=settings.database_echo)
        app.state.db_engine = engine
        app.state.session_factory = create_session_factory(engine)
        yield
        await engine.dispose()

    app = FastAPI(
        title="ProjectHub API",
        version=__version__,
        description="API REST de ProjectHub. Contrats : docs/conception/ProjectHub-interfaces.md",
        lifespan=lifespan,
    )
    app.middleware("http")(request_id_middleware)
    install_problem_handlers(app)

    app.include_router(health.router)
    # Les routeurs des modules (/v1/auth, /v1/me, /v1/workspaces...) sont ajoutés ici au fil de N0.

    return app


app = create_app()
