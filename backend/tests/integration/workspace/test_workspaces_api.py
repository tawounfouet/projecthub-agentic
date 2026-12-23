"""API des espaces et des membres, de bout en bout (issue #8).

Invariants de N0 vérifiés ici :
- un utilisateur n'accède jamais aux données d'un espace dont il n'est pas membre, sur
  toutes les routes (`test_isolation_*`) ;
- un espace garde toujours au moins un propriétaire, via l'API.
"""

import re
from uuid import UUID

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.pool import NullPool

from projecthub.shared.ids import new_id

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


@pytest.fixture
def people(api):
    def make(name: str) -> Person:
        return Person(api, name)

    return make


@pytest.fixture
def add_member(database_url):
    """Ajoute directement une appartenance (les invitations arrivent avec #9)."""

    def add(slug: str, person: Person, role: str) -> None:
        engine = create_engine(database_url, poolclass=NullPool)
        try:
            with engine.begin() as connection:
                connection.execute(
                    text(
                        "INSERT INTO workspace.membership "
                        "(id, workspace_id, user_id, role, joined_at) "
                        "SELECT :id, id, :user_id, :role, now() FROM workspace.workspace "
                        "WHERE slug = :slug"
                    ),
                    {"id": new_id(), "user_id": person.id, "role": role, "slug": slug},
                )
        finally:
            engine.dispose()

    return add


def members_of(person: Person, slug: str) -> dict[str, dict]:
    response = person.client.get(f"/v1/workspaces/{slug}/members")
    assert response.status_code == 200, response.text
    return {m["email"]: m for m in response.json()["data"]}


# Création et lecture


def test_the_creator_becomes_owner(people):
    alice = people("alice")
    response = alice.create("WebTech Solutions")

    assert response.status_code == 201, response.text
    body = response.json()
    assert body["slug"] == "webtech-solutions"
    assert body["role"] == "owner"
    assert body["version"] == 1
    assert response.headers["location"] == "/v1/workspaces/webtech-solutions"
    assert response.headers["etag"] == '"1"'

    listed = alice.client.get("/v1/workspaces").json()
    assert [(w["slug"], w["role"]) for w in listed["data"]] == [("webtech-solutions", "owner")]
    assert listed["next_cursor"] is None

    detail = alice.client.get("/v1/workspaces/webtech-solutions")
    assert detail.status_code == 200
    assert detail.headers["etag"] == '"1"'
    assert members_of(alice, "webtech-solutions")["alice@exemple.fr"]["role"] == "owner"


def test_a_slug_is_unique_and_validated(people):
    alice, bob = people("alice"), people("bob")
    alice.create("Seqens Data", slug="seqens")

    assert_problem(bob.create("Autre", slug="seqens"), 409, "slug_already_used")
    assert_problem(bob.create("Autre", slug="Pas Valide!"), 422, "validation_failed")
    assert_problem(bob.create("   "), 422, "validation_failed")


def test_creation_is_idempotent_with_a_key(people):
    alice = people("alice")
    headers = {"Idempotency-Key": "creation-1"}

    first = alice.create("Playground", headers=headers)
    again = alice.create("Playground", headers=headers)

    assert again.status_code == 201
    assert again.json() == first.json()
    assert again.headers["idempotent-replayed"] == "true"
    assert again.headers["location"] == "/v1/workspaces/playground"
    assert len(alice.client.get("/v1/workspaces").json()["data"]) == 1
    assert_problem(alice.create("Autre nom", headers=headers), 409, "idempotency_conflict")


def test_workspaces_need_a_session_and_a_csrf_token(api, people):
    assert_problem(api.get("/v1/workspaces"), 401, "unauthenticated")
    alice = people("alice")
    del alice.client.headers["X-CSRF-Token"]
    assert_problem(alice.create("Sans CSRF"), 403, "csrf_failed")


def test_the_list_is_paginated(people):
    alice = people("alice")
    for name in ("Un", "Deux", "Trois"):
        alice.create(f"Espace {name}")

    first = alice.client.get("/v1/workspaces?limit=2").json()
    second = alice.client.get(f"/v1/workspaces?limit=2&cursor={first['next_cursor']}").json()

    slugs = [w["slug"] for w in first["data"] + second["data"]]
    assert slugs == ["espace-un", "espace-deux", "espace-trois"]
    assert second["next_cursor"] is None
    assert_problem(
        alice.client.get("/v1/workspaces?cursor=pas-un-curseur"), 422, "validation_failed"
    )


# Isolation : un non-membre ne voit rien et ne touche à rien


def test_isolation_on_every_route(people):
    alice, bob = people("alice"), people("bob")
    alice.create("Espace Alice", slug="espace-alice")
    base = "/v1/workspaces/espace-alice"
    member = f"{base}/members/{alice.id}"
    if_match = {"If-Match": '"1"'}

    calls = {
        "GET espace": lambda c: c.get(base),
        "PATCH espace": lambda c: c.patch(base, json={"name": "Pris"}, headers=if_match),
        "GET membres": lambda c: c.get(f"{base}/members"),
        "PATCH membre": lambda c: c.patch(member, json={"role": "guest"}, headers=if_match),
        "DELETE membre": lambda c: c.delete(member),
    }
    unknown = "/v1/workspaces/espace-inconnu"
    expected = assert_problem(bob.client.get(unknown), 404, "not_found")
    for name, call in calls.items():
        body = assert_problem(call(bob.client), 404, "not_found")
        # Même réponse qu'un espace inexistant : l'API ne révèle pas quels espaces existent.
        assert (body["title"], body.get("detail")) == (expected["title"], expected.get("detail")), (
            name
        )

    assert bob.client.get("/v1/workspaces").json()["data"] == []
    detail = alice.client.get(base).json()
    assert (detail["name"], detail["version"]) == ("Espace Alice", 1)
    assert members_of(alice, "espace-alice")["alice@exemple.fr"]["role"] == "owner"


def test_a_member_of_another_workspace_cannot_be_reached_through_mine(people):
    """Alice administre son espace ; Bob n'est membre que du sien. Passer par l'espace d'Alice
    ne permet pas de toucher à l'appartenance de Bob ailleurs."""
    alice, bob = people("alice"), people("bob")
    alice.create("Espace Alice", slug="espace-alice")
    bob.create("Espace Bob", slug="espace-bob")
    target = f"/v1/workspaces/espace-alice/members/{bob.id}"

    assert_problem(
        alice.client.patch(target, json={"role": "guest"}, headers={"If-Match": '"1"'}),
        404,
        "not_found",
    )
    assert_problem(alice.client.delete(target), 404, "not_found")
    assert members_of(bob, "espace-bob")["bob@exemple.fr"]["role"] == "owner"


# Rôles


def test_what_each_role_may_do(people, add_member):
    owner, admin, member, guest = (people(n) for n in ("olive", "adam", "mia", "gus"))
    owner.create("Atelier", slug="atelier")
    for person, role in ((admin, "admin"), (member, "member"), (guest, "guest")):
        add_member("atelier", person, role)
    base = "/v1/workspaces/atelier"

    # guest : voit l'espace, pas les membres
    assert guest.client.get(base).json()["role"] == "guest"
    assert_problem(guest.client.get(f"{base}/members"), 403, "forbidden")

    # member : voit les membres, ne modifie rien
    assert len(members_of(member, "atelier")) == 4
    assert_problem(
        member.client.patch(base, json={"name": "X"}, headers={"If-Match": '"1"'}),
        403,
        "forbidden",
    )
    assert_problem(
        member.client.patch(
            f"{base}/members/{guest.id}", json={"role": "member"}, headers={"If-Match": '"1"'}
        ),
        403,
        "forbidden",
    )
    assert_problem(member.client.delete(f"{base}/members/{guest.id}"), 403, "forbidden")

    # admin : renomme, change les rôles et retire, mais ne touche pas à la propriété
    renamed = admin.client.patch(
        base, json={"name": "Atelier WebTech"}, headers={"If-Match": '"1"'}
    )
    assert renamed.status_code == 200, renamed.text
    assert renamed.headers["etag"] == '"2"'
    promoted = admin.client.patch(
        f"{base}/members/{guest.id}", json={"role": "member"}, headers={"If-Match": '"1"'}
    )
    assert promoted.status_code == 200, promoted.text
    assert (promoted.json()["role"], promoted.headers["etag"]) == ("member", '"2"')
    assert_problem(
        admin.client.patch(
            f"{base}/members/{member.id}", json={"role": "owner"}, headers={"If-Match": '"1"'}
        ),
        403,
        "forbidden",
    )
    assert_problem(
        admin.client.patch(
            f"{base}/members/{owner.id}", json={"role": "admin"}, headers={"If-Match": '"1"'}
        ),
        403,
        "forbidden",
    )
    assert_problem(admin.client.delete(f"{base}/members/{owner.id}"), 403, "forbidden")
    assert admin.client.delete(f"{base}/members/{guest.id}").status_code == 204
    assert_problem(guest.client.get(base), 404, "not_found")  # retiré : l'espace disparaît


def test_patch_requires_the_current_version(people):
    alice = people("alice")
    alice.create("Versions", slug="versions")
    base = "/v1/workspaces/versions"

    assert_problem(alice.client.patch(base, json={"name": "A"}), 428, "version_required")
    renamed = alice.client.patch(base, json={"name": "A"}, headers={"If-Match": '"1"'})
    assert renamed.status_code == 200, renamed.text
    stale = assert_problem(
        alice.client.patch(base, json={"name": "B"}, headers={"If-Match": '"1"'}),
        412,
        "version_conflict",
    )
    assert stale["current_version"] == 2


# Au moins un propriétaire, via l'API


def test_the_last_owner_can_neither_be_demoted_nor_removed(people, add_member):
    alice, bob = people("alice"), people("bob")
    alice.create("Propriété", slug="propriete")
    add_member("propriete", bob, "admin")
    base = "/v1/workspaces/propriete"
    me = f"{base}/members/{alice.id}"

    assert_problem(
        alice.client.patch(me, json={"role": "admin"}, headers={"If-Match": '"1"'}),
        409,
        "last_owner",
    )
    assert_problem(alice.client.delete(me), 409, "last_owner")

    # Après avoir nommé Bob propriétaire, Alice peut se retirer.
    handover = alice.client.patch(
        f"{base}/members/{bob.id}", json={"role": "owner"}, headers={"If-Match": '"1"'}
    )
    assert handover.status_code == 200, handover.text
    assert alice.client.delete(me).status_code == 204
    assert members_of(bob, "propriete")["bob@exemple.fr"]["role"] == "owner"
    assert len(members_of(bob, "propriete")) == 1


def test_any_member_can_leave_but_not_the_last_owner(people, add_member):
    """Quitter un espace : `DELETE /members/{son propre id}`, quel que soit le rôle."""
    alice, gus, mia = people("alice"), people("gus"), people("mia")
    alice.create("Départs", slug="departs")
    add_member("departs", gus, "guest")
    add_member("departs", mia, "member")
    base = "/v1/workspaces/departs"

    assert gus.client.delete(f"{base}/members/{gus.id}").status_code == 204
    assert_problem(gus.client.get(base), 404, "not_found")
    assert_problem(mia.client.delete(f"{base}/members/{alice.id}"), 403, "forbidden")
    assert_problem(alice.client.delete(f"{base}/members/{alice.id}"), 409, "last_owner")
    assert set(members_of(alice, "departs")) == {"alice@exemple.fr", "mia@exemple.fr"}
