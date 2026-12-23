from fastapi.testclient import TestClient

from projecthub.entrypoints.web import create_app
from projecthub.settings import Settings


def test_readyz_is_ready_when_the_database_answers(database_url):
    app = create_app(Settings(database_url=database_url, environment="test"))
    with TestClient(app) as client:
        response = client.get("/readyz")
    assert response.status_code == 200
    assert response.json() == {"status": "ready"}
