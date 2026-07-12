import pytest

pytestmark = pytest.mark.asyncio


DUMMY_JOB = {
    "name": "nightly-cleanup",
    "description": "Cleans up temp files",
    "job_type": "dummy",
    "payload": {"duration_seconds": 0.1},
    "schedule_type": "interval",
    "schedule_value": "3600",
    "max_retries": 2,
    "timeout_seconds": 10,
    "enabled": True,
}


async def test_create_job_success(client):
    resp = await client.post("/api/jobs", json=DUMMY_JOB)
    assert resp.status_code == 201
    body = resp.json()
    assert body["name"] == "nightly-cleanup"
    assert body["status"] == "pending"
    assert body["next_run_at"] is not None
    assert body["retry_count"] == 0


async def test_create_job_invalid_cron_rejected(client):
    payload = {**DUMMY_JOB, "schedule_type": "cron", "schedule_value": "not a cron"}
    resp = await client.post("/api/jobs", json=payload)
    assert resp.status_code == 422


async def test_create_http_job_requires_url(client):
    payload = {
        **DUMMY_JOB,
        "job_type": "http_request",
        "payload": {"method": "GET"},  # missing 'url'
    }
    resp = await client.post("/api/jobs", json=payload)
    assert resp.status_code == 422


async def test_create_shell_job_requires_command(client):
    payload = {**DUMMY_JOB, "job_type": "shell_command", "payload": {}}
    resp = await client.post("/api/jobs", json=payload)
    assert resp.status_code == 422


async def test_get_job(client):
    created = (await client.post("/api/jobs", json=DUMMY_JOB)).json()
    resp = await client.get(f"/api/jobs/{created['id']}")
    assert resp.status_code == 200
    assert resp.json()["id"] == created["id"]


async def test_get_job_not_found(client):
    resp = await client.get("/api/jobs/00000000-0000-0000-0000-000000000000")
    assert resp.status_code == 404


async def test_list_jobs_pagination(client):
    for i in range(3):
        await client.post("/api/jobs", json={**DUMMY_JOB, "name": f"job-{i}"})

    resp = await client.get("/api/jobs", params={"limit": 2, "offset": 0})
    body = resp.json()
    assert resp.status_code == 200
    assert body["total"] == 3
    assert len(body["items"]) == 2


async def test_list_jobs_filter_by_search(client):
    await client.post("/api/jobs", json={**DUMMY_JOB, "name": "backup-db"})
    await client.post("/api/jobs", json={**DUMMY_JOB, "name": "send-report"})

    resp = await client.get("/api/jobs", params={"search": "backup"})
    body = resp.json()
    assert body["total"] == 1
    assert body["items"][0]["name"] == "backup-db"


async def test_update_job_reschedules(client):
    created = (await client.post("/api/jobs", json=DUMMY_JOB)).json()
    resp = await client.put(
        f"/api/jobs/{created['id']}",
        json={"schedule_type": "interval", "schedule_value": "60"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["schedule_value"] == "60"
    assert body["status"] == "pending"


async def test_pause_and_resume_job(client):
    created = (await client.post("/api/jobs", json=DUMMY_JOB)).json()
    job_id = created["id"]

    paused = await client.post(f"/api/jobs/{job_id}/pause")
    assert paused.status_code == 200
    assert paused.json()["status"] == "paused"
    assert paused.json()["enabled"] is False
    assert paused.json()["next_run_at"] is None

    resumed = await client.post(f"/api/jobs/{job_id}/resume")
    assert resumed.status_code == 200
    assert resumed.json()["status"] == "pending"
    assert resumed.json()["enabled"] is True
    assert resumed.json()["next_run_at"] is not None


async def test_trigger_job_now(client):
    created = (await client.post("/api/jobs", json=DUMMY_JOB)).json()
    resp = await client.post(f"/api/jobs/{created['id']}/trigger")
    assert resp.status_code == 200
    assert resp.json()["status"] == "pending"


async def test_delete_job(client):
    created = (await client.post("/api/jobs", json=DUMMY_JOB)).json()
    resp = await client.delete(f"/api/jobs/{created['id']}")
    assert resp.status_code == 204

    resp = await client.get(f"/api/jobs/{created['id']}")
    assert resp.status_code == 404


async def test_health_endpoint(client):
    resp = await client.get("/api/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


async def test_stats_endpoint(client):
    await client.post("/api/jobs", json=DUMMY_JOB)
    resp = await client.get("/api/stats")
    assert resp.status_code == 200
    body = resp.json()
    assert body["total_jobs"] == 1
    assert body["enabled_jobs"] == 1
