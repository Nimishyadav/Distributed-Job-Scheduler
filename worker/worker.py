"""
Distributed asyncio worker.

Multiple instances of this process can run concurrently (as separate
containers / replicas). Coordination happens purely through Postgres:
each poll cycle claims a batch of due jobs using
`SELECT ... FOR UPDATE SKIP LOCKED`, so two workers can never grab the
same job. This is the same pattern used by real-world queue systems
(e.g. Postgres-backed job queues like `pgqueuer`, `graphile-worker`).
"""
from __future__ import annotations

import asyncio
import logging
import os
import signal
import socket
import subprocess  # noqa: F401  (documented but subprocess handled via asyncio below)
import time
from datetime import datetime, timedelta, timezone

import httpx
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app import models
from app.config import settings
from app.database import AsyncSessionLocal, engine
from app.scheduler_logic import compute_next_run, compute_retry_delay, utcnow

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] [%(name)s] %(message)s",
)
log = logging.getLogger("worker")

WORKER_ID = os.environ.get("WORKER_ID") or f"worker-{socket.gethostname()}"
POLL_INTERVAL = settings.worker_poll_interval_seconds
BATCH_SIZE = settings.worker_batch_size

shutdown_event = asyncio.Event()


# ---------------------------------------------------------------------------
# Job execution handlers
# ---------------------------------------------------------------------------
async def run_dummy(job: models.Job) -> str:
    duration = float(job.payload.get("duration_seconds", 1))
    fail_probability = float(job.payload.get("fail_probability", 0))
    await asyncio.sleep(duration)
    if fail_probability:
        import random

        if random.random() < fail_probability:
            raise RuntimeError("Simulated dummy-job failure (fail_probability triggered)")
    return f"dummy job slept {duration}s"


async def run_http_request(job: models.Job) -> str:
    url = job.payload["url"]
    method = job.payload.get("method", "GET").upper()
    headers = job.payload.get("headers", {})
    body = job.payload.get("body")

    async with httpx.AsyncClient(timeout=job.timeout_seconds) as client:
        response = await client.request(method, url, headers=headers, json=body)
    response.raise_for_status()
    snippet = response.text[:2000]
    return f"HTTP {response.status_code} {method} {url}\n{snippet}"


async def run_shell_command(job: models.Job) -> str:
    command = job.payload["command"]
    proc = await asyncio.create_subprocess_shell(
        command,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    stdout, stderr = await proc.communicate()
    stdout_text = stdout.decode(errors="replace")[:4000]
    stderr_text = stderr.decode(errors="replace")[:4000]

    if proc.returncode != 0:
        raise RuntimeError(
            f"Command exited with code {proc.returncode}\nSTDOUT:\n{stdout_text}\nSTDERR:\n{stderr_text}"
        )
    return f"exit_code=0\nSTDOUT:\n{stdout_text}\nSTDERR:\n{stderr_text}"


HANDLERS = {
    models.JobType.DUMMY: run_dummy,
    models.JobType.HTTP_REQUEST: run_http_request,
    models.JobType.SHELL_COMMAND: run_shell_command,
}


# ---------------------------------------------------------------------------
# Claiming & execution
# ---------------------------------------------------------------------------
async def claim_due_jobs(db: AsyncSession) -> list[models.Job]:
    """
    Atomically claim up to BATCH_SIZE due jobs for this worker.

    Uses FOR UPDATE SKIP LOCKED so concurrent worker replicas never
    contend for, or double-process, the same row.
    """
    now = utcnow()
    stmt = (
        select(models.Job)
        .where(
            models.Job.enabled.is_(True),
            models.Job.status == models.JobStatus.PENDING,
            models.Job.next_run_at.is_not(None),
            models.Job.next_run_at <= now,
        )
        .order_by(models.Job.next_run_at.asc())
        .limit(BATCH_SIZE)
        .with_for_update(skip_locked=True)
    )
    result = await db.execute(stmt)
    jobs = list(result.scalars().all())

    for job in jobs:
        job.status = models.JobStatus.QUEUED
        job.locked_by = WORKER_ID
        job.locked_at = now

    await db.commit()  # releases row locks, but status change persists
    return jobs


async def execute_job(job_id: str) -> None:
    """Run a single claimed job end-to-end in its own DB session."""
    async with AsyncSessionLocal() as db:
        job = await db.get(models.Job, job_id)
        if job is None:
            return

        attempt = job.retry_count + 1
        job.status = models.JobStatus.RUNNING
        await db.commit()

        run = models.JobRun(
            job_id=job.id,
            attempt=attempt,
            status=models.RunStatus.RUNNING,
            worker_id=WORKER_ID,
        )
        db.add(run)
        await db.commit()
        await db.refresh(run)

        handler = HANDLERS.get(job.job_type)
        start = time.monotonic()
        try:
            if handler is None:
                raise RuntimeError(f"No handler registered for job_type={job.job_type}")
            output = await asyncio.wait_for(handler(job), timeout=job.timeout_seconds)
            run.status = models.RunStatus.SUCCESS
            run.output = output
        except asyncio.TimeoutError:
            run.status = models.RunStatus.TIMEOUT
            run.error = f"Job exceeded timeout of {job.timeout_seconds}s"
        except Exception as exc:  # noqa: BLE001 - we want to capture any handler failure
            run.status = models.RunStatus.FAILED
            run.error = str(exc)[:8000]

        run.finished_at = datetime.now(timezone.utc)
        run.duration_ms = int((time.monotonic() - start) * 1000)
        await db.commit()

        await _reschedule_job(db, job, run)


async def _reschedule_job(db: AsyncSession, job: models.Job, run: models.JobRun) -> None:
    """Advance a job's schedule / retry state after a run finishes."""
    now = utcnow()
    job.last_run_at = now
    job.locked_by = None
    job.locked_at = None

    if run.status == models.RunStatus.SUCCESS:
        job.retry_count = 0
        job.status = models.JobStatus.SUCCESS
        next_run = compute_next_run(job.schedule_type, job.schedule_value, after=now)
        job.next_run_at = next_run
        if next_run is not None:
            job.status = models.JobStatus.PENDING
    else:
        job.retry_count += 1
        if job.retry_count <= job.max_retries:
            delay = compute_retry_delay(job.retry_count, settings.job_retry_backoff_base_seconds)
            job.status = models.JobStatus.PENDING
            job.next_run_at = now + timedelta(seconds=delay)
            log.info(
                "Job %s failed attempt %s/%s, retrying in %.1fs",
                job.id, job.retry_count, job.max_retries, delay,
            )
        else:
            job.status = models.JobStatus.FAILED
            next_run = compute_next_run(job.schedule_type, job.schedule_value, after=now)
            job.next_run_at = next_run
            if next_run is not None:
                # recurring job: let it try again on its normal cadence after
                # exhausting retries for this cycle
                job.retry_count = 0
            log.warning("Job %s exhausted retries (%s)", job.id, job.max_retries)

    await db.commit()


# ---------------------------------------------------------------------------
# Main loop
# ---------------------------------------------------------------------------
async def poll_once() -> int:
    async with AsyncSessionLocal() as db:
        jobs = await claim_due_jobs(db)

    if not jobs:
        return 0

    log.info("Claimed %d job(s): %s", len(jobs), [j.name for j in jobs])
    await asyncio.gather(*(execute_job(j.id) for j in jobs))
    return len(jobs)


async def main() -> None:
    log.info("Worker '%s' starting (poll_interval=%.1fs, batch_size=%d)",
              WORKER_ID, POLL_INTERVAL, BATCH_SIZE)

    loop = asyncio.get_running_loop()
    for sig in (signal.SIGTERM, signal.SIGINT):
        try:
            loop.add_signal_handler(sig, shutdown_event.set)
        except NotImplementedError:
            pass  # Windows dev environments

    while not shutdown_event.is_set():
        try:
            claimed = await poll_once()
        except Exception:  # noqa: BLE001
            log.exception("Error during poll cycle")
            claimed = 0

        if claimed == 0:
            try:
                await asyncio.wait_for(shutdown_event.wait(), timeout=POLL_INTERVAL)
            except asyncio.TimeoutError:
                pass

    log.info("Worker '%s' shutting down", WORKER_ID)
    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
