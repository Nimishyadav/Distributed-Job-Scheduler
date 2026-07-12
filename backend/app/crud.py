from datetime import datetime, timedelta, timezone

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app import models, schemas
from app.scheduler_logic import compute_initial_run


async def create_job(db: AsyncSession, data: schemas.JobCreate) -> models.Job:
    job = models.Job(
        name=data.name,
        description=data.description,
        job_type=data.job_type,
        payload=data.payload,
        schedule_type=data.schedule_type,
        schedule_value=data.schedule_value,
        max_retries=data.max_retries,
        timeout_seconds=data.timeout_seconds,
        enabled=data.enabled,
        status=models.JobStatus.PENDING if data.enabled else models.JobStatus.PAUSED,
        next_run_at=compute_initial_run(data.schedule_type, data.schedule_value)
        if data.enabled
        else None,
    )
    db.add(job)
    await db.commit()
    await db.refresh(job)
    return job


async def get_job(db: AsyncSession, job_id: str) -> models.Job | None:
    return await db.get(models.Job, job_id)


async def list_jobs(
    db: AsyncSession,
    *,
    status: models.JobStatus | None = None,
    job_type: models.JobType | None = None,
    search: str | None = None,
    limit: int = 50,
    offset: int = 0,
) -> tuple[list[models.Job], int]:
    stmt = select(models.Job)
    count_stmt = select(func.count()).select_from(models.Job)

    if status is not None:
        stmt = stmt.where(models.Job.status == status)
        count_stmt = count_stmt.where(models.Job.status == status)
    if job_type is not None:
        stmt = stmt.where(models.Job.job_type == job_type)
        count_stmt = count_stmt.where(models.Job.job_type == job_type)
    if search:
        pattern = f"%{search}%"
        stmt = stmt.where(models.Job.name.ilike(pattern))
        count_stmt = count_stmt.where(models.Job.name.ilike(pattern))

    total = (await db.execute(count_stmt)).scalar_one()
    stmt = stmt.order_by(models.Job.created_at.desc()).limit(limit).offset(offset)
    items = (await db.execute(stmt)).scalars().all()
    return list(items), total


async def update_job(
    db: AsyncSession, job: models.Job, data: schemas.JobUpdate
) -> models.Job:
    changes = data.model_dump(exclude_unset=True)

    schedule_changed = "schedule_type" in changes or "schedule_value" in changes
    for field, value in changes.items():
        setattr(job, field, value)

    if "enabled" in changes:
        if changes["enabled"] is False:
            job.status = models.JobStatus.PAUSED
            job.next_run_at = None
        else:
            job.status = models.JobStatus.PENDING
            schedule_changed = True

    if schedule_changed and job.enabled:
        job.next_run_at = compute_initial_run(job.schedule_type, job.schedule_value)
        job.status = models.JobStatus.PENDING

    await db.commit()
    await db.refresh(job)
    return job


async def delete_job(db: AsyncSession, job: models.Job) -> None:
    await db.delete(job)
    await db.commit()


async def set_job_status(
    db: AsyncSession, job: models.Job, status: models.JobStatus, **fields
) -> models.Job:
    job.status = status
    for k, v in fields.items():
        setattr(job, k, v)
    await db.commit()
    await db.refresh(job)
    return job


async def trigger_job_now(db: AsyncSession, job: models.Job) -> models.Job:
    job.next_run_at = datetime.now(timezone.utc)
    job.status = models.JobStatus.PENDING
    job.enabled = True
    await db.commit()
    await db.refresh(job)
    return job


async def list_runs_for_job(
    db: AsyncSession, job_id: str, limit: int = 50, offset: int = 0
) -> tuple[list[models.JobRun], int]:
    stmt = (
        select(models.JobRun)
        .where(models.JobRun.job_id == job_id)
        .order_by(models.JobRun.started_at.desc())
        .limit(limit)
        .offset(offset)
    )
    count_stmt = select(func.count()).select_from(models.JobRun).where(
        models.JobRun.job_id == job_id
    )
    total = (await db.execute(count_stmt)).scalar_one()
    items = (await db.execute(stmt)).scalars().all()
    return list(items), total


async def get_run(db: AsyncSession, run_id: str) -> models.JobRun | None:
    return await db.get(models.JobRun, run_id)


async def get_stats(db: AsyncSession) -> schemas.StatsResponse:
    total_jobs = (await db.execute(select(func.count()).select_from(models.Job))).scalar_one()
    enabled_jobs = (
        await db.execute(
            select(func.count()).select_from(models.Job).where(models.Job.enabled.is_(True))
        )
    ).scalar_one()
    paused_jobs = (
        await db.execute(
            select(func.count())
            .select_from(models.Job)
            .where(models.Job.status == models.JobStatus.PAUSED)
        )
    ).scalar_one()
    running_jobs = (
        await db.execute(
            select(func.count())
            .select_from(models.Job)
            .where(models.Job.status == models.JobStatus.RUNNING)
        )
    ).scalar_one()
    failed_jobs = (
        await db.execute(
            select(func.count())
            .select_from(models.Job)
            .where(models.Job.status == models.JobStatus.FAILED)
        )
    ).scalar_one()

    since = datetime.now(timezone.utc) - timedelta(hours=24)
    runs_last_24h = (
        await db.execute(
            select(func.count())
            .select_from(models.JobRun)
            .where(models.JobRun.started_at >= since)
        )
    ).scalar_one()
    success_last_24h = (
        await db.execute(
            select(func.count())
            .select_from(models.JobRun)
            .where(
                models.JobRun.started_at >= since,
                models.JobRun.status == models.RunStatus.SUCCESS,
            )
        )
    ).scalar_one()

    success_rate = (success_last_24h / runs_last_24h) if runs_last_24h else None

    return schemas.StatsResponse(
        total_jobs=total_jobs,
        enabled_jobs=enabled_jobs,
        paused_jobs=paused_jobs,
        running_jobs=running_jobs,
        failed_jobs=failed_jobs,
        runs_last_24h=runs_last_24h,
        success_rate_last_24h=success_rate,
    )
