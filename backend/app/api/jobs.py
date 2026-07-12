from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app import crud, models, schemas
from app.database import get_db

router = APIRouter(prefix="/jobs", tags=["jobs"])


async def _get_job_or_404(job_id: str, db: AsyncSession) -> models.Job:
    job = await crud.get_job(db, job_id)
    if job is None:
        raise HTTPException(status_code=404, detail=f"Job '{job_id}' not found")
    return job


@router.post("", response_model=schemas.JobRead, status_code=201)
async def create_job(payload: schemas.JobCreate, db: AsyncSession = Depends(get_db)):
    return await crud.create_job(db, payload)


@router.get("", response_model=schemas.JobListResponse)
async def list_jobs(
    status: models.JobStatus | None = None,
    job_type: models.JobType | None = None,
    search: str | None = None,
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: AsyncSession = Depends(get_db),
):
    items, total = await crud.list_jobs(
        db, status=status, job_type=job_type, search=search, limit=limit, offset=offset
    )
    return schemas.JobListResponse(items=items, total=total, limit=limit, offset=offset)


@router.get("/{job_id}", response_model=schemas.JobRead)
async def get_job(job_id: str, db: AsyncSession = Depends(get_db)):
    return await _get_job_or_404(job_id, db)


@router.put("/{job_id}", response_model=schemas.JobRead)
async def update_job(
    job_id: str, payload: schemas.JobUpdate, db: AsyncSession = Depends(get_db)
):
    job = await _get_job_or_404(job_id, db)
    return await crud.update_job(db, job, payload)


@router.delete("/{job_id}", status_code=204)
async def delete_job(job_id: str, db: AsyncSession = Depends(get_db)):
    job = await _get_job_or_404(job_id, db)
    await crud.delete_job(db, job)


@router.post("/{job_id}/pause", response_model=schemas.JobRead)
async def pause_job(job_id: str, db: AsyncSession = Depends(get_db)):
    job = await _get_job_or_404(job_id, db)
    return await crud.set_job_status(
        db, job, models.JobStatus.PAUSED, enabled=False, next_run_at=None
    )


@router.post("/{job_id}/resume", response_model=schemas.JobRead)
async def resume_job(job_id: str, db: AsyncSession = Depends(get_db)):
    from app.scheduler_logic import compute_initial_run

    job = await _get_job_or_404(job_id, db)
    next_run = compute_initial_run(job.schedule_type, job.schedule_value)
    return await crud.set_job_status(
        db, job, models.JobStatus.PENDING, enabled=True, next_run_at=next_run
    )


@router.post("/{job_id}/trigger", response_model=schemas.JobRead)
async def trigger_job(job_id: str, db: AsyncSession = Depends(get_db)):
    """Force a job to run immediately, regardless of its schedule."""
    job = await _get_job_or_404(job_id, db)
    return await crud.trigger_job_now(db, job)


@router.get("/{job_id}/runs", response_model=schemas.JobRunListResponse)
async def get_job_runs(
    job_id: str,
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: AsyncSession = Depends(get_db),
):
    await _get_job_or_404(job_id, db)
    items, total = await crud.list_runs_for_job(db, job_id, limit=limit, offset=offset)
    return schemas.JobRunListResponse(items=items, total=total, limit=limit, offset=offset)
