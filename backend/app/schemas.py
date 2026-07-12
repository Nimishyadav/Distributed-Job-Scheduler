from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models import JobStatus, JobType, RunStatus, ScheduleType


# ---------------------------------------------------------------------------
# Jobs
# ---------------------------------------------------------------------------
class JobBase(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    description: str | None = None
    job_type: JobType
    payload: dict[str, Any] = Field(default_factory=dict)
    schedule_type: ScheduleType
    schedule_value: str
    max_retries: int = Field(default=3, ge=0, le=20)
    timeout_seconds: int = Field(default=30, ge=1, le=3600)
    enabled: bool = True

    @field_validator("schedule_value")
    @classmethod
    def validate_schedule_value(cls, v: str, info) -> str:
        schedule_type = info.data.get("schedule_type")
        if schedule_type == ScheduleType.INTERVAL:
            if not v.isdigit() or int(v) <= 0:
                raise ValueError("interval schedule_value must be a positive integer (seconds)")
        elif schedule_type == ScheduleType.CRON:
            from croniter import croniter

            if not croniter.is_valid(v):
                raise ValueError(f"'{v}' is not a valid cron expression")
        elif schedule_type == ScheduleType.ONCE:
            try:
                datetime.fromisoformat(v.replace("Z", "+00:00"))
            except ValueError as exc:
                raise ValueError("once schedule_value must be an ISO-8601 datetime") from exc
        return v

    @field_validator("payload")
    @classmethod
    def validate_payload(cls, v: dict[str, Any], info) -> dict[str, Any]:
        job_type = info.data.get("job_type")
        if job_type == JobType.HTTP_REQUEST and "url" not in v:
            raise ValueError("http_request jobs require a 'url' key in payload")
        if job_type == JobType.SHELL_COMMAND and "command" not in v:
            raise ValueError("shell_command jobs require a 'command' key in payload")
        return v


class JobCreate(JobBase):
    pass


class JobUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=255)
    description: str | None = None
    payload: dict[str, Any] | None = None
    schedule_type: ScheduleType | None = None
    schedule_value: str | None = None
    max_retries: int | None = Field(default=None, ge=0, le=20)
    timeout_seconds: int | None = Field(default=None, ge=1, le=3600)
    enabled: bool | None = None


class JobRead(JobBase):
    model_config = ConfigDict(from_attributes=True)

    id: str
    status: JobStatus
    retry_count: int
    next_run_at: datetime | None
    last_run_at: datetime | None
    created_at: datetime
    updated_at: datetime


class JobListResponse(BaseModel):
    items: list[JobRead]
    total: int
    limit: int
    offset: int


# ---------------------------------------------------------------------------
# Job Runs
# ---------------------------------------------------------------------------
class JobRunRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    job_id: str
    attempt: int
    status: RunStatus
    started_at: datetime
    finished_at: datetime | None
    duration_ms: int | None
    output: str | None
    error: str | None
    worker_id: str | None


class JobRunListResponse(BaseModel):
    items: list[JobRunRead]
    total: int
    limit: int
    offset: int


# ---------------------------------------------------------------------------
# Misc
# ---------------------------------------------------------------------------
class StatsResponse(BaseModel):
    total_jobs: int
    enabled_jobs: int
    paused_jobs: int
    running_jobs: int
    failed_jobs: int
    runs_last_24h: int
    success_rate_last_24h: float | None


class HealthResponse(BaseModel):
    status: str
    version: str
