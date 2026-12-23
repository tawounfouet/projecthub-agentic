"""Processus web : API REST v1 (et, à partir de N4, réception des webhooks)."""

from fastapi import FastAPI

from projecthub import __version__
from projecthub.shared.http import health
from projecthub.shared.http.problem import install_problem_handlers
from projecthub.shared.http.request_id import request_id_middleware


def create_app() -> FastAPI:
    app = FastAPI(
        title="ProjectHub API",
        version=__version__,
        description="API REST de ProjectHub. Contrats : docs/conception/ProjectHub-interfaces.md",
    )
    app.middleware("http")(request_id_middleware)
    install_problem_handlers(app)

    app.include_router(health.router)
    # Les routeurs des modules (/v1/auth, /v1/me, /v1/workspaces...) sont ajoutés ici au fil de N0.

    return app


app = create_app()
