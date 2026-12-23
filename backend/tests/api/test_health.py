from projecthub import __version__


def test_healthz_reports_ok_version_and_environment(client):
    response = client.get("/healthz")
    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "version": __version__,
        "environment": "test",
        "release": None,
    }


def test_healthz_reports_the_deployed_release(client, monkeypatch):
    """Le déploiement compare cette valeur au SHA attendu (workflow Déploiement)."""
    from projecthub.settings import get_settings

    monkeypatch.setenv("PROJECTHUB_RELEASE", "abc123")
    get_settings.cache_clear()
    try:
        assert client.get("/healthz").json()["release"] == "abc123"
    finally:
        get_settings.cache_clear()


def test_request_id_is_generated_when_missing(client):
    response = client.get("/healthz")
    assert response.headers["X-Request-Id"].startswith("req_")


def test_safe_incoming_request_id_is_echoed(client):
    response = client.get("/healthz", headers={"X-Request-Id": "abc-123"})
    assert response.headers["X-Request-Id"] == "abc-123"


def test_unsafe_incoming_request_id_is_replaced(client):
    response = client.get("/healthz", headers={"X-Request-Id": "<script>"})
    assert response.headers["X-Request-Id"].startswith("req_")
