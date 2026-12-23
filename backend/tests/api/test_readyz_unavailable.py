from fastapi.testclient import TestClient

from projecthub.entrypoints.web import create_app
from projecthub.settings import Settings

UNREACHABLE = "postgresql+psycopg://nobody:nothing@127.0.0.1:1/nowhere"


def test_readyz_reports_database_unavailable_as_a_problem():
    app = create_app(Settings(database_url=UNREACHABLE, environment="test"))
    with TestClient(app, raise_server_exceptions=False) as client:
        response = client.get("/readyz")
    assert response.status_code == 503
    assert response.headers["content-type"].startswith("application/problem+json")
    assert response.json()["code"] == "database_unavailable"
