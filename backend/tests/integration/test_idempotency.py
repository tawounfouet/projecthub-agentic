from datetime import UTC, datetime, timedelta

import pytest

from projecthub.shared.clock import FixedClock
from projecthub.shared.errors import IdempotencyConflictError
from projecthub.shared.idempotency import IdempotencyStore, request_fingerprint

SCOPE = "user:0193f6b1"
KEY = "6f1c2a90-3b1e-4f7a-9d2e-1b8c0a7e5d44"
FIRST = request_fingerprint("POST", "/v1/workspaces", b'{"name":"A"}')
OTHER = request_fingerprint("POST", "/v1/workspaces", b'{"name":"B"}')


@pytest.fixture
def clock():
    return FixedClock(datetime(2027, 1, 12, 9, 0, tzinfo=UTC))


async def test_unknown_key_has_no_stored_response(db_session, clock):
    assert await IdempotencyStore(db_session, clock).get(SCOPE, KEY, FIRST) is None


async def test_same_key_and_same_request_replays_the_response(db_session, clock):
    """Un même POST rejoué avec la même clé renvoie la même réponse, sans nouvel effet."""
    store = IdempotencyStore(db_session, clock)
    await store.save(SCOPE, KEY, FIRST, 201, {"id": "ws-1"})

    stored = await store.get(SCOPE, KEY, FIRST)
    assert stored is not None
    assert (stored.status_code, stored.body) == (201, {"id": "ws-1"})


async def test_same_key_with_another_request_is_a_conflict(db_session, clock):
    store = IdempotencyStore(db_session, clock)
    await store.save(SCOPE, KEY, FIRST, 201, {"id": "ws-1"})
    with pytest.raises(IdempotencyConflictError):
        await store.get(SCOPE, KEY, OTHER)


async def test_keys_are_isolated_by_scope(db_session, clock):
    store = IdempotencyStore(db_session, clock)
    await store.save(SCOPE, KEY, FIRST, 201, {"id": "ws-1"})
    assert await store.get("user:someone-else", KEY, OTHER) is None


async def test_expired_key_is_forgotten_and_can_be_reused(db_session, clock):
    store = IdempotencyStore(db_session, clock)
    await store.save(SCOPE, KEY, FIRST, 201, {"id": "ws-1"})

    clock.advance(timedelta(hours=24))
    assert await store.get(SCOPE, KEY, OTHER) is None
    await store.save(SCOPE, KEY, OTHER, 201, {"id": "ws-2"})
    assert (await store.get(SCOPE, KEY, OTHER)).body == {"id": "ws-2"}
