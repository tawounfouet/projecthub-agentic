"""Aides des tests d'API du module workspace : personnes connectées, membres."""

import re
from uuid import UUID

from fastapi.testclient import TestClient

PASSWORD = "une phrase de passe solide"


def assert_problem(response, status, code):
    assert response.status_code == status, response.text
    assert response.headers["content-type"].startswith("application/problem+json")
    assert response.json()["code"] == code
    return response.json()


class Person:
    """Un utilisateur connecté, avec son propre client HTTP (cookies et jeton CSRF)."""

    def __init__(self, api: TestClient, name: str) -> None:
        email = f"{name}@exemple.fr"
        api.post(
            "/v1/auth/signup", json={"email": email, "display_name": name, "password": PASSWORD}
        )
        message = api.app.state.email_sender.outbox[-1]
        token = re.search(r"token=([A-Za-z0-9_-]+)", message.text).group(1)
        api.post("/v1/auth/verify-email", json={"token": token})

        self.client = TestClient(api.app, raise_server_exceptions=False)
        login = self.client.post("/v1/auth/login", json={"email": email, "password": PASSWORD})
        assert login.status_code == 200, login.text
        self.client.headers["X-CSRF-Token"] = login.json()["csrf_token"]
        self.id = UUID(login.json()["user"]["id"])
        self.email = email

    def create(self, name: str, slug: str | None = None, **kwargs):
        body = {"name": name} | ({"slug": slug} if slug else {})
        return self.client.post("/v1/workspaces", json=body, **kwargs)


def members_of(person: Person, slug: str) -> dict[str, dict]:
    response = person.client.get(f"/v1/workspaces/{slug}/members")
    assert response.status_code == 200, response.text
    return {m["email"]: m for m in response.json()["data"]}
