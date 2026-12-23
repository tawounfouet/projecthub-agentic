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
    return TestClient(app, raise_server_exceptions=False)
