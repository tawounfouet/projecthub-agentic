import os

import pytest
from fastapi.testclient import TestClient

os.environ.setdefault("PROJECTHUB_ENVIRONMENT", "test")

from projecthub.entrypoints.web import create_app


@pytest.fixture
def app():
    return create_app()


@pytest.fixture
def client(app):
    # Le bloc `with` exécute le cycle de vie de l'application (création du moteur de base).
    # Le moteur ne se connecte qu'à la première requête : ces tests n'exigent pas PostgreSQL.
    with TestClient(app, raise_server_exceptions=False) as test_client:
        yield test_client
