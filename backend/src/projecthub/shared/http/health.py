"""Point de santé pour les sondes d'infrastructure (proxy, supervision)."""

from fastapi import APIRouter
from pydantic import BaseModel

from projecthub import __version__
from projecthub.settings import get_settings

router = APIRouter(tags=["santé"])


class Health(BaseModel):
    status: str
    version: str
    environment: str


@router.get("/healthz", response_model=Health)
def healthz() -> Health:
    return Health(status="ok", version=__version__, environment=get_settings().environment)
