import time
import uuid

from projecthub.shared.ids import new_id


def test_new_id_is_a_version_7_uuid_with_rfc_variant():
    value = new_id()
    assert value.version == 7
    assert value.variant == uuid.RFC_4122


def test_new_id_embeds_current_time_in_milliseconds():
    before = time.time_ns() // 1_000_000
    value = new_id()
    after = time.time_ns() // 1_000_000
    timestamp_ms = value.int >> 80
    assert before <= timestamp_ms <= after


def test_new_ids_are_unique_and_sortable_across_milliseconds():
    first = new_id()
    time.sleep(0.002)
    second = new_id()
    assert first != second
    assert first < second
