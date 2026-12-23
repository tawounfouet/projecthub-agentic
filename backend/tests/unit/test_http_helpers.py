import pytest

from projecthub.shared.errors import (
    ValidationFailedError,
    VersionConflictError,
    VersionRequiredError,
)
from projecthub.shared.http.pagination import decode_cursor, encode_cursor
from projecthub.shared.http.versioning import ensure_version, etag, parse_if_match
from projecthub.shared.idempotency import request_fingerprint

# If-Match et ETag


@pytest.mark.parametrize("header", ['"7"', 'W/"7"', " 7 "])
def test_if_match_is_parsed(header):
    assert parse_if_match(header) == 7


@pytest.mark.parametrize("header", [None, "", "   "])
def test_missing_if_match_requires_a_version(header):
    with pytest.raises(VersionRequiredError):
        parse_if_match(header)


def test_malformed_if_match_is_a_validation_error():
    with pytest.raises(ValidationFailedError):
        parse_if_match('"seven"')


def test_outdated_version_is_a_conflict_carrying_the_current_version():
    with pytest.raises(VersionConflictError) as caught:
        ensure_version(expected=7, current=8)
    assert caught.value.extra == {"current_version": 8}


def test_etag_quotes_the_version():
    assert etag(3) == '"3"'


# Curseurs de pagination


def test_cursor_round_trip():
    values = {"created_at": "2027-01-12T09:00:00+00:00", "id": "0193f6c2"}
    assert decode_cursor(encode_cursor(values)) == values


@pytest.mark.parametrize("cursor", ["%%%", "bm90LWpzb24", encode_cursor({}) + "!", "WzEsMl0"])
def test_invalid_cursor_is_a_validation_error(cursor):
    with pytest.raises(ValidationFailedError):
        decode_cursor(cursor)


# Empreinte des requêtes idempotentes


def test_fingerprint_depends_on_method_path_and_body():
    base = request_fingerprint("POST", "/v1/workspaces", b'{"name":"A"}')
    assert base == request_fingerprint("post", "/v1/workspaces", b'{"name":"A"}')
    assert base != request_fingerprint("POST", "/v1/workspaces", b'{"name":"B"}')
    assert base != request_fingerprint("POST", "/v1/projects", b'{"name":"A"}')
