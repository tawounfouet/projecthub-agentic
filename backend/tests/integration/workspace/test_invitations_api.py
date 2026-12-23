"""Invitations de bout en bout (issue #9) : inviter, lister, révoquer, accepter.

Invariant de N0 vérifié ici : une invitation expirée, révoquée ou déjà acceptée est refusée.
"""

import re
from datetime import timedelta

from projecthub.shared.clock import FixedClock
from projecthub.shared.ratelimit import FailureLimiter
from tests.integration.workspace.helpers import assert_problem, members_of

BASE = "/v1/workspaces/atelier"


def invite(admin, email, role="member", **kwargs):
    return admin.client.post(f"{BASE}/invitations", json={"email": email, "role": role}, **kwargs)


def token_sent_to(api, email):
    message = next(m for m in reversed(api.app.state.email_sender.outbox) if m.to == email)
    return re.search(r"token=([A-Za-z0-9_-]+)", message.text).group(1)


def accept(person, token):
    return person.client.post(f"/v1/invitations/{token}/accept")


def test_an_accepted_invitation_creates_the_membership_with_its_role(api, people):
    alice, grace = people("alice"), people("grace")
    alice.create("Atelier", slug="atelier")

    sent = invite(alice, "grace@exemple.fr", role="admin")
    assert sent.status_code == 201, sent.text
    assert sent.json()["role"] == "admin"
    assert sent.headers["location"] == f"{BASE}/invitations/{sent.json()['id']}"
    assert "token" not in sent.json()

    message = api.app.state.email_sender.outbox[-1]
    assert message.to == "grace@exemple.fr"
    assert "Atelier" in message.subject and "alice" in message.subject
    assert "https://app.test/invitations/accept?token=" in message.text
    pending = alice.client.get(f"{BASE}/invitations").json()["data"]
    assert [i["email"] for i in pending] == ["grace@exemple.fr"]

    accepted = accept(grace, token_sent_to(api, "grace@exemple.fr"))
    assert accepted.status_code == 200, accepted.text
    assert (accepted.json()["slug"], accepted.json()["role"]) == ("atelier", "admin")
    assert members_of(grace, "atelier")["grace@exemple.fr"]["role"] == "admin"
    assert alice.client.get(f"{BASE}/invitations").json()["data"] == []


def test_an_invitation_cannot_be_used_twice(api, people):
    alice, grace = people("alice"), people("grace")
    alice.create("Atelier", slug="atelier")
    invite(alice, "grace@exemple.fr")
    token = token_sent_to(api, "grace@exemple.fr")

    assert accept(grace, token).status_code == 200
    assert_problem(accept(grace, token), 409, "invitation_unavailable")


def test_an_expired_invitation_is_refused_and_the_address_can_be_invited_again(api, people):
    alice, grace = people("alice"), people("grace")
    alice.create("Atelier", slug="atelier")
    invite(alice, "grace@exemple.fr")
    old_token = token_sent_to(api, "grace@exemple.fr")

    start = api.app.state.clock.now()
    api.app.state.clock = FixedClock(start + timedelta(days=7, seconds=1))
    assert_problem(accept(grace, old_token), 409, "invitation_unavailable")
    assert alice.client.get(f"{BASE}/invitations").json()["data"] == []

    assert invite(alice, "grace@exemple.fr").status_code == 201
    assert_problem(accept(grace, old_token), 409, "invitation_unavailable")
    assert accept(grace, token_sent_to(api, "grace@exemple.fr")).status_code == 200


def test_a_revoked_invitation_is_refused(api, people):
    alice, grace = people("alice"), people("grace")
    alice.create("Atelier", slug="atelier")
    invitation_id = invite(alice, "grace@exemple.fr").json()["id"]
    token = token_sent_to(api, "grace@exemple.fr")

    assert alice.client.delete(f"{BASE}/invitations/{invitation_id}").status_code == 204
    assert alice.client.delete(f"{BASE}/invitations/{invitation_id}").status_code == 204
    assert_problem(accept(grace, token), 409, "invitation_unavailable")
    assert_problem(grace.client.get(BASE), 404, "not_found")


def test_an_accepted_invitation_cannot_be_revoked(api, people):
    alice, grace = people("alice"), people("grace")
    alice.create("Atelier", slug="atelier")
    invitation_id = invite(alice, "grace@exemple.fr").json()["id"]
    accept(grace, token_sent_to(api, "grace@exemple.fr"))

    assert_problem(
        alice.client.delete(f"{BASE}/invitations/{invitation_id}"), 409, "invitation_unavailable"
    )


def test_a_forwarded_link_does_not_let_someone_else_in(api, people):
    alice, grace, mallory = people("alice"), people("grace"), people("mallory")
    alice.create("Atelier", slug="atelier")
    invite(alice, "grace@exemple.fr")
    token = token_sent_to(api, "grace@exemple.fr")

    assert_problem(accept(mallory, token), 403, "forbidden")
    assert_problem(mallory.client.get(BASE), 404, "not_found")
    assert accept(grace, token).status_code == 200  # toujours valable pour Grace


def test_accepting_needs_a_session_and_a_known_token(api, people):
    assert_problem(api.post("/v1/invitations/jeton-inconnu/accept"), 401, "unauthenticated")
    grace = people("grace")
    assert_problem(accept(grace, "jeton-inconnu"), 404, "not_found")


def test_an_existing_member_keeps_their_role(api, people, add_member):
    alice, grace = people("alice"), people("grace")
    alice.create("Atelier", slug="atelier")
    invite(alice, "grace@exemple.fr", role="guest")
    add_member("atelier", grace, "admin")  # entrée entre-temps par un autre chemin

    accepted = accept(grace, token_sent_to(api, "grace@exemple.fr"))
    assert accepted.status_code == 200
    assert accepted.json()["role"] == "admin"


def test_invitation_rules(api, people, add_member):
    alice, mia = people("alice"), people("mia")
    alice.create("Atelier", slug="atelier")
    add_member("atelier", mia, "member")

    assert_problem(invite(alice, "mia@exemple.fr"), 409, "already_member")
    assert_problem(invite(alice, "MIA@exemple.fr"), 409, "already_member")
    assert invite(alice, "bob@exemple.fr").status_code == 201
    assert_problem(invite(alice, "Bob@Exemple.fr"), 409, "invitation_pending")
    assert_problem(invite(alice, "x@exemple.fr", role="owner"), 422, "validation_failed")
    assert_problem(invite(alice, "pas-une-adresse"), 422, "validation_failed")
    assert_problem(invite(mia, "y@exemple.fr"), 403, "forbidden")
    assert_problem(mia.client.get(f"{BASE}/invitations"), 403, "forbidden")


def test_isolation_of_invitations(api, people):
    """Un non-membre ne voit ni ne touche aux invitations d'un espace ; l'admin d'un autre
    espace ne peut pas révoquer une invitation d'ici en passant par le sien."""
    alice, bob = people("alice"), people("bob")
    alice.create("Atelier", slug="atelier")
    bob.create("Espace Bob", slug="espace-bob")
    invitation_id = invite(alice, "grace@exemple.fr").json()["id"]

    assert_problem(bob.client.get(f"{BASE}/invitations"), 404, "not_found")
    assert_problem(invite(bob, "z@exemple.fr"), 404, "not_found")
    assert_problem(bob.client.delete(f"{BASE}/invitations/{invitation_id}"), 404, "not_found")
    assert_problem(
        bob.client.delete(f"/v1/workspaces/espace-bob/invitations/{invitation_id}"),
        404,
        "not_found",
    )
    assert len(alice.client.get(f"{BASE}/invitations").json()["data"]) == 1


def test_inviting_is_idempotent_with_a_key(api, people):
    alice = people("alice")
    alice.create("Atelier", slug="atelier")
    headers = {"Idempotency-Key": "invitation-grace"}
    before = len(api.app.state.email_sender.outbox)

    first = invite(alice, "grace@exemple.fr", headers=headers)
    again = invite(alice, "grace@exemple.fr", headers=headers)

    assert again.status_code == 201
    assert again.json() == first.json()
    assert len(api.app.state.email_sender.outbox) == before + 1  # un seul e-mail


def test_invitations_are_rate_limited_per_workspace(api, people):
    alice = people("alice")
    alice.create("Atelier", slug="atelier")
    api.app.state.invitation_limiter = FailureLimiter(
        max_failures=2, window=timedelta(hours=1), clock=api.app.state.clock
    )

    assert invite(alice, "a@exemple.fr").status_code == 201
    assert invite(alice, "b@exemple.fr").status_code == 201
    assert_problem(invite(alice, "c@exemple.fr"), 429, "rate_limited")


# Invitations reçues (écran E02) : sans le lien de l'e-mail


def test_received_invitations_are_listed_and_accepted_without_the_link(api, people):
    alice, grace = people("alice"), people("grace")
    alice.create("Atelier", slug="atelier")
    invite(alice, "Grace@Exemple.fr", role="guest")

    received = grace.client.get("/v1/me/invitations")
    assert received.status_code == 200, received.text
    [item] = received.json()
    assert (item["workspace_name"], item["workspace_slug"], item["role"]) == (
        "Atelier",
        "atelier",
        "guest",
    )
    assert item["invited_by_name"] == "alice"
    assert "token" not in item and "email" not in item

    accepted = grace.client.post(f"/v1/me/invitations/{item['id']}/accept")
    assert accepted.status_code == 200, accepted.text
    assert accepted.json()["role"] == "guest"
    assert grace.client.get("/v1/me/invitations").json() == []
    assert_problem(
        grace.client.post(f"/v1/me/invitations/{item['id']}/accept"), 409, "invitation_unavailable"
    )


def test_someone_elses_invitation_is_neither_listed_nor_accepted(api, people):
    alice, grace, mallory = people("alice"), people("grace"), people("mallory")
    alice.create("Atelier", slug="atelier")
    invitation_id = invite(alice, "grace@exemple.fr").json()["id"]

    assert mallory.client.get("/v1/me/invitations").json() == []
    assert_problem(
        mallory.client.post(f"/v1/me/invitations/{invitation_id}/accept"), 404, "not_found"
    )
    assert_problem(mallory.client.get(BASE), 404, "not_found")
    assert len(grace.client.get("/v1/me/invitations").json()) == 1


def test_expired_and_revoked_invitations_are_not_listed(api, people):
    alice, grace = people("alice"), people("grace")
    alice.create("Atelier", slug="atelier")
    alice.create("Labo", slug="labo")
    invite(alice, "grace@exemple.fr")
    revoked = alice.client.post(
        "/v1/workspaces/labo/invitations", json={"email": "grace@exemple.fr", "role": "member"}
    ).json()["id"]
    alice.client.delete(f"/v1/workspaces/labo/invitations/{revoked}")
    assert [i["workspace_slug"] for i in grace.client.get("/v1/me/invitations").json()] == [
        "atelier"
    ]

    start = api.app.state.clock.now()
    api.app.state.clock = FixedClock(start + timedelta(days=8))
    assert grace.client.get("/v1/me/invitations").json() == []
