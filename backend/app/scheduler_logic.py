"""
Pure functions for computing when a job should run next.

Kept dependency-free from FastAPI/SQLAlchemy so it can be unit tested in
isolation and reused identically by the API layer (e.g. to preview a
schedule) and by the worker (to advance a job after it runs).
"""
from datetime import datetime, timedelta, timezone

from croniter import croniter

from app.models import ScheduleType


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def compute_initial_run(schedule_type: ScheduleType, schedule_value: str) -> datetime | None:
    """The first next_run_at for a freshly created job."""
    now = utcnow()

    if schedule_type == ScheduleType.ONCE:
        run_at = datetime.fromisoformat(schedule_value.replace("Z", "+00:00"))
        if run_at.tzinfo is None:
            run_at = run_at.replace(tzinfo=timezone.utc)
        return run_at

    if schedule_type == ScheduleType.INTERVAL:
        return now + timedelta(seconds=int(schedule_value))

    if schedule_type == ScheduleType.CRON:
        return croniter(schedule_value, now).get_next(datetime)

    raise ValueError(f"Unsupported schedule_type: {schedule_type}")


def compute_next_run(
    schedule_type: ScheduleType, schedule_value: str, after: datetime | None = None
) -> datetime | None:
    """
    The next_run_at to set *after* a job has just executed.

    Returns None for `once` jobs, since they never run again.
    """
    base = after or utcnow()

    if schedule_type == ScheduleType.ONCE:
        return None

    if schedule_type == ScheduleType.INTERVAL:
        return base + timedelta(seconds=int(schedule_value))

    if schedule_type == ScheduleType.CRON:
        return croniter(schedule_value, base).get_next(datetime)

    raise ValueError(f"Unsupported schedule_type: {schedule_type}")


def compute_retry_delay(attempt: int, base_seconds: float = 5.0) -> float:
    """Exponential backoff: base * 2^(attempt-1), capped at 15 minutes."""
    delay = base_seconds * (2 ** max(attempt - 1, 0))
    return min(delay, 900.0)
