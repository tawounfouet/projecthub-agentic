"""Toutes les erreurs de l'API suivent application/problem+json (RFC 9457) avec un code stable."""

from pydantic import BaseModel

from projecthub.shared.errors import ConflictError, NotFoundError, ValidationFailedError


class LastOwnerError(ConflictError):
    code = "last_owner"
    title = "Un espace doit garder au moins un propriétaire"


class BadNameError(ValidationFailedError):
    field = "name"


class Payload(BaseModel):
    name: str
    count: int


def add_test_routes(app):
    @app.get("/_test/not-found")
    def raise_not_found():
        raise NotFoundError("Le projet PH est introuvable.")

    @app.get("/_test/conflict")
    def raise_conflict():
        raise LastOwnerError(user_id="u1")

    @app.post("/_test/validate")
    def validate(payload: Payload):
        return payload

    @app.get("/_test/bad-name")
    def raise_bad_name():
        raise BadNameError("Le nom doit contenir entre 1 et 80 caractères.")

    @app.get("/_test/bad-role")
    def raise_bad_role():
        raise ValidationFailedError("On n'invite pas un propriétaire.", field="role")

    @app.get("/_test/crash")
    def crash():
        raise RuntimeError("boom")


def assert_problem(response, status, code):
    assert response.status_code == status
    assert response.headers["content-type"].startswith("application/problem+json")
    body = response.json()
    assert body["status"] == status
    assert body["code"] == code
    assert body["type"].endswith(code)
    assert body["request_id"]
    return body


def test_unknown_route_returns_not_found_problem(client):
    body = assert_problem(client.get("/does-not-exist"), 404, "not_found")
    assert body["instance"] == "/does-not-exist"


def test_domain_not_found_keeps_its_detail(app, client):
    add_test_routes(app)
    body = assert_problem(client.get("/_test/not-found"), 404, "not_found")
    assert body["detail"] == "Le projet PH est introuvable."


def test_business_conflict_uses_its_own_code_and_extra_fields(app, client):
    add_test_routes(app)
    body = assert_problem(client.get("/_test/conflict"), 409, "last_owner")
    assert body["title"] == "Un espace doit garder au moins un propriétaire"
    assert body["user_id"] == "u1"


def test_validation_errors_list_each_field(app, client):
    add_test_routes(app)
    body = assert_problem(
        client.post("/_test/validate", json={"name": "x"}), 422, "validation_failed"
    )
    assert any(error["loc"][-1] == "count" for error in body["errors"])
    count = next(error for error in body["errors"] if error["field"] == "count")
    assert count["message"] == "Ce champ est obligatoire."


def test_domain_validation_errors_name_their_field(app, client):
    """L'interface affiche le message à côté du champ concerné."""
    add_test_routes(app)
    body = assert_problem(client.get("/_test/bad-name"), 422, "validation_failed")
    assert body["errors"] == [
        {"field": "name", "message": "Le nom doit contenir entre 1 et 80 caractères."}
    ]
    body = assert_problem(client.get("/_test/bad-role"), 422, "validation_failed")
    assert body["errors"][0]["field"] == "role"
    assert "field" not in body


def test_method_not_allowed_is_a_problem(client):
    assert_problem(client.post("/healthz"), 405, "method_not_allowed")


def test_unexpected_errors_do_not_leak_details(app, client):
    add_test_routes(app)
    body = assert_problem(client.get("/_test/crash"), 500, "internal_error")
    assert "boom" not in str(body)
