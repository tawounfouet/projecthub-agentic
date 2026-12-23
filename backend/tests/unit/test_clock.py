from datetime import UTC, datetime, timedelta

import pytest

from projecthub.shared.clock import FixedClock, SystemClock


def test_system_clock_returns_utc():
    assert SystemClock().now().tzinfo is UTC


def test_fixed_clock_is_frozen_until_advanced():
    clock = FixedClock(datetime(2027, 1, 12, 9, 0, tzinfo=UTC))
    assert clock.now() == datetime(2027, 1, 12, 9, 0, tzinfo=UTC)
    clock.advance(timedelta(minutes=5))
    assert clock.now() == datetime(2027, 1, 12, 9, 5, tzinfo=UTC)


def test_fixed_clock_refuses_naive_datetimes():
    with pytest.raises(ValueError):
        FixedClock(datetime(2027, 1, 12, 9, 0))
