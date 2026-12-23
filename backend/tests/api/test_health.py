from projecthub import __version__


def test_healthz_reports_ok_version_and_environment(client):
    response = client.get("/healthz")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "version": __version__, "environment": "test"}


def test_request_id_is_generated_when_missing(client):
    response = client.get("/healthz")
    assert response.headers["X-Request-Id"].startswith("req_")


def test_safe_incoming_request_id_is_echoed(client):
    response = client.get("/healthz", headers={"X-Request-Id": "abc-123"})
    assert response.headers["X-Request-Id"] == "abc-123"


def test_unsafe_incoming_request_id_is_replaced(client):
    response = client.get("/healthz", headers={"X-Request-Id": "<script>"})
    assert response.headers["X-Request-Id"].startswith("req_")
