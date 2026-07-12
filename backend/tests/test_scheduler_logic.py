from datetime import datetime, timedelta, timezone

import pytest

from app.models import ScheduleType
from app.scheduler_logic import (
    compute_initial_run,
    compute_next_run,
    compute_retry_delay,
)


def test_interval_initial_run_is_in_future():
    now = datetime.now(timezone.utc)
    next_run = compute_initial_run(ScheduleType.INTERVAL, "60")
    assert next_run > now
    assert next_run <= now + timedelta(seconds=61)


def test_interval_next_run_advances_by_exact_delta():
    base = datetime(2026, 1, 1, 12, 0, 0, tzinfo=timezone.utc)
    next_run = compute_next_run(ScheduleType.INTERVAL, "300", after=base)
    assert next_run == base + timedelta(seconds=300)


def test_once_has_no_next_run_after_execution():
    assert compute_next_run(ScheduleType.ONCE, "2026-01-01T00:00:00Z") is None


def test_once_initial_run_parses_iso_datetime():
    result = compute_initial_run(ScheduleType.ONCE, "2030-06-15T09:30:00Z")
    assert result == datetime(2030, 6, 15, 9, 30, 0, tzinfo=timezone.utc)


def test_cron_next_run_matches_expression():
    # "0 * * * *" -> top of every hour
    base = datetime(2026, 3, 1, 10, 15, 0, tzinfo=timezone.utc)
    next_run = compute_next_run(ScheduleType.CRON, "0 * * * *", after=base)
    assert next_run == datetime(2026, 3, 1, 11, 0, 0, tzinfo=timezone.utc)


def test_cron_daily_expression():
    base = datetime(2026, 3, 1, 23, 59, 0, tzinfo=timezone.utc)
    next_run = compute_next_run(ScheduleType.CRON, "0 0 * * *", after=base)
    assert next_run == datetime(2026, 3, 2, 0, 0, 0, tzinfo=timezone.utc)


def test_unsupported_schedule_type_raises():
    with pytest.raises(ValueError):
        compute_next_run("bogus", "1")  # type: ignore[arg-type]


@pytest.mark.parametrize(
    "attempt,base,expected",
    [
        (1, 5.0, 5.0),
        (2, 5.0, 10.0),
        (3, 5.0, 20.0),
        (4, 5.0, 40.0),
    ],
)
def test_retry_delay_grows_exponentially(attempt, base, expected):
    assert compute_retry_delay(attempt, base_seconds=base) == expected


def test_retry_delay_is_capped():
    delay = compute_retry_delay(attempt=20, base_seconds=5.0)
    assert delay == 900.0
