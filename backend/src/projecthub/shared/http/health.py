"""Sondes pour l'infrastructure : /healthz (le processus répond) et /readyz (il peut servir)."""

from fastapi import APIRouter, Request
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine

from projecthub import __version__
from projecthub.settings import get_settings
from projecthub.shared.errors import DatabaseUnavailableError

router = APIRouter(tags=["santé"])


class Health(BaseModel):
    status: str
    version: str
    environment: str
    release: str | None = None


class Readiness(BaseModel):
    status: str


@router.get("/healthz", response_model=Health)
def healthz() -> Health:
    settings = get_settings()
    return Health(
        status="ok",
        version=__version__,
        environment=settings.environment,
        release=settings.release,
    )


@router.get("/readyz", response_model=Readiness)
async def readyz(request: Request) -> Readiness:
    engine: AsyncEngine = request.app.state.db_engine
    try:
        async with engine.connect() as connection:
            await connection.execute(text("SELECT 1"))
    except Exception as exc:
        raise DatabaseUnavailableError() from exc
    return Readiness(status="ready")
