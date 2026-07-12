"""
Tests for the worker's job execution handlers.

The worker module lives outside the `backend/` package (it's built into
its own Docker image, sharing `app/` via the build context), so we add
its directory to sys.path for testing rather than duplicating the code.
"""
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

pytestmark = pytest.mark.asyncio

WORKER_DIR = Path(__file__).resolve().parents[2] / "worker"
sys.path.insert(0, str(WORKER_DIR))

import worker  # noqa: E402


def make_job(job_type, payload, timeout_seconds=5):
    return SimpleNamespace(job_type=job_type, payload=payload, timeout_seconds=timeout_seconds)


async def test_run_dummy_succeeds_quickly():
    job = make_job("dummy", {"duration_seconds": 0.01, "fail_probability": 0})
    output = await worker.run_dummy(job)
    assert "slept" in output


async def test_run_dummy_always_fails_when_probability_is_one():
    job = make_job("dummy", {"duration_seconds": 0.01, "fail_probability": 1})
    with pytest.raises(RuntimeError, match="Simulated"):
        await worker.run_dummy(job)


async def test_run_shell_command_success():
    job = make_job("shell_command", {"command": "echo hello-worker"})
    output = await worker.run_shell_command(job)
    assert "hello-worker" in output
    assert "exit_code=0" in output


async def test_run_shell_command_nonzero_exit_raises():
    job = make_job("shell_command", {"command": "exit 7"})
    with pytest.raises(RuntimeError, match="exited with code 7"):
        await worker.run_shell_command(job)


async def test_run_shell_command_captures_stderr():
    job = make_job("shell_command", {"command": "echo oops 1>&2; exit 1"})
    with pytest.raises(RuntimeError, match="oops"):
        await worker.run_shell_command(job)


async def test_claim_due_jobs_uses_skip_locked_query(monkeypatch):
    """The claim query must filter on enabled + pending + due next_run_at,
    and lock rows FOR UPDATE SKIP LOCKED (rendered under the Postgres dialect)."""
    from sqlalchemy.dialects import postgresql

    captured = {}

    class FakeResult:
        def scalars(self):
            class S:
                def all(self_inner):
                    return []
            return S()

    class FakeSession:
        async def execute(self, stmt):
            captured["stmt"] = stmt
            return FakeResult()

        async def commit(self):
            captured["committed"] = True

    jobs = await worker.claim_due_jobs(FakeSession())
    assert jobs == []
    assert captured.get("committed") is True

    compiled = str(captured["stmt"].compile(dialect=postgresql.dialect()))
    assert "FOR UPDATE" in compiled.upper()
    assert "SKIP LOCKED" in compiled.upper()
    assert "jobs.enabled" in compiled.lower()
    assert "jobs.next_run_at" in compiled.lower()
