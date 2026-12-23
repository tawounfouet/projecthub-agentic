"""Processus web : API REST v1 (et, à partir de N4, réception des webhooks)."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import datetime, timedelta

from fastapi import FastAPI

from projecthub import __version__
from projecthub.identity.interface import routes as identity_routes
from projecthub.settings import Settings, get_settings
from projecthub.shared.captcha import build_captcha_verifier
from projecthub.shared.clock import SystemClock
from projecthub.shared.db import create_engine, create_session_factory
from projecthub.shared.email import build_email_sender
from projecthub.shared.http import health
from projecthub.shared.http.problem import install_problem_handlers
from projecthub.shared.http.request_id import request_id_middleware
from projecthub.shared.ratelimit import FailureLimiter
from projecthub.workspace import api as workspace_api
from projecthub.workspace.interface import routes as workspace_routes


class _StateClock:
    """Lit toujours `app.state.clock` : les tests peuvent le remplacer après la création."""

    def __init__(self, app: FastAPI) -> None:
        self._app = app

    def now(self) -> datetime:
        return self._app.state.clock.now()


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        engine = create_engine(
            settings.database_url,
            echo=settings.database_echo,
            null_pool=settings.database_null_pool,
        )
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
    # Dépendances partagées, remplaçables dans les tests (horloge figée, e-mails en mémoire).
    app.state.settings = settings
    app.state.clock = SystemClock()
    app.state.email_sender = build_email_sender(settings)
    app.state.captcha_verifier = build_captcha_verifier(settings)
    # GET /v1/me liste les espaces de l'utilisateur sans qu'identity importe workspace.
    app.state.workspace_directory = workspace_api.list_user_workspaces
    app.state.login_limiter = FailureLimiter(
        max_failures=5, window=timedelta(minutes=15), clock=_StateClock(app)
    )
    app.state.email_request_limiter = FailureLimiter(
        max_failures=3, window=timedelta(minutes=15), clock=_StateClock(app)
    )
    # Invitations envoyées par espace : un espace ne sert pas à inonder des boîtes inconnues.
    app.state.invitation_limiter = FailureLimiter(
        max_failures=50, window=timedelta(hours=1), clock=_StateClock(app)
    )

    app.middleware("http")(request_id_middleware)
    install_problem_handlers(app)

    app.include_router(health.router)
    app.include_router(identity_routes.router)
    app.include_router(identity_routes.me_router)
    app.include_router(workspace_routes.router)
    app.include_router(workspace_routes.invitations_router)
    app.include_router(workspace_routes.my_invitations_router)

    return app


app = create_app()
