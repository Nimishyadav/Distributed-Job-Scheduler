
# Distributed Job Scheduler

A full-stack job scheduler: define jobs (HTTP calls, shell commands, or
simulated "dummy" tasks) on a one-time, interval, or cron schedule, and a
pool of asyncio workers picks them up, runs them, retries failures with
exponential backoff, and records full execution history.

## Architecture

```
┌────────────┐      REST      ┌────────────┐
│  Frontend  │ ─────────────▶ │  Backend   │
│ React + TS │                │  FastAPI   │
└────────────┘                └─────┬──────┘
                                     │ SQLAlchemy (async)
                                     ▼
                              ┌────────────┐
                              │ PostgreSQL │◀──────┐
                              └────────────┘       │ SELECT ... FOR UPDATE
                                     ▲              │ SKIP LOCKED
                                     │              │
                              ┌──────┴─────┐  ┌─────┴──────┐
                              │  Worker 1  │  │  Worker N  │
                              │  asyncio   │  │  asyncio   │
                              └────────────┘  └────────────┘
```

**Distribution model:** workers don't talk to each other or to a broker.
Every poll cycle, each worker runs `SELECT ... FOR UPDATE SKIP LOCKED`
against `jobs` to atomically claim a batch of due jobs — Postgres itself
guarantees no two workers ever claim the same row. This means workers can
be scaled horizontally (`docker compose up --scale worker=N`) with zero
additional coordination infrastructure.

**Job lifecycle:** `pending → queued → running → success | failed`, with
`paused` and `cancelled` as terminal/administrative states. Every attempt
is recorded as a `JobRun` row (status, output, error, duration, which
worker ran it), independent of the parent job's current state.

**Scheduling:** three schedule types — `once` (an ISO datetime),
`interval` (seconds), and `cron` (standard 5-field cron, via `croniter`).
`app/scheduler_logic.py` is pure and side-effect free, shared identically
by the API (for validation/preview) and the worker (for advancing a job
after it runs).

**Retries:** on failure, a job's `retry_count` increments and it's
rescheduled after an exponential backoff (`base * 2^(attempt-1)`, capped
at 15 minutes). After `max_retries` is exhausted, the job is marked
`failed`; if it's a recurring job (interval/cron), it still resumes on
its normal cadence next cycle rather than staying stuck forever.

## Stack

| Layer         | Technology                                      |
|---------------|--------------------------------------------------|
| Backend API   | Python, FastAPI, SQLAlchemy 2.0 (async), Pydantic v2 |
| Worker        | Python, asyncio, same SQLAlchemy models as the API |
| Database      | PostgreSQL 16                                    |
| Migrations    | Alembic                                          |
| Frontend      | React 18, TypeScript, Tailwind CSS, Vite         |
| Testing       | Pytest, pytest-asyncio, httpx (in-memory SQLite)  |
| Deployment    | Docker Compose                                   |

## Project layout

```
job-scheduler/
├── docker-compose.yml
├── backend/            FastAPI app, Alembic migrations, Pytest tests
│   ├── app/
│   │   ├── main.py         FastAPI app + router registration
│   │   ├── models.py       SQLAlchemy ORM models (Job, JobRun)
│   │   ├── schemas.py      Pydantic request/response schemas
│   │   ├── crud.py         DB access layer
│   │   ├── scheduler_logic.py   pure scheduling math (shared with worker)
│   │   └── api/             jobs / runs / stats routers
│   ├── alembic/            migration environment + versions
│   └── tests/               API + scheduling-logic tests
├── worker/
│   └── worker.py           polling loop, job claiming, execution handlers
└── frontend/
    └── src/
        ├── api.ts           typed fetch client
        ├── types.ts         shared TS types (mirrors Pydantic schemas)
        └── components/       Dashboard, JobList, JobForm, JobDetail, ...
```

## Running it

### Docker Compose (recommended)

```bash
docker compose up --build
```

This starts Postgres, runs Alembic migrations automatically (via the
backend's entrypoint), then brings up the API, two worker replicas, and
the frontend.

- Frontend: http://localhost:3000
- API: http://localhost:8000 (interactive docs at `/docs`)

Scale workers up or down at any time:

```bash
docker compose up --scale worker=5
```

### Local development (without Docker)

Backend:

```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp ../.env.example .env   # point DATABASE_URL at a local Postgres
alembic upgrade head
uvicorn app.main:app --reload
```

Worker (in a second terminal, same virtualenv/env vars):

```bash
cd backend
python ../worker/worker.py
```

Frontend:

```bash
cd frontend
npm install
npm run dev
```

## Testing

```bash
cd backend
pip install -r requirements.txt
pytest -v
```

Tests run against an in-memory SQLite database via a FastAPI dependency
override, so no Postgres instance is required to run the suite. Coverage
includes job CRUD, validation (invalid cron expressions, missing
job-type-specific payload fields), pause/resume/trigger lifecycle
actions, and the pure scheduling math (interval/cron/once next-run
calculation, exponential backoff).

## API overview

| Method | Path                     | Description                          |
|--------|--------------------------|---------------------------------------|
| POST   | `/api/jobs`               | Create a job                          |
| GET    | `/api/jobs`                | List jobs (search, status filter, pagination) |
| GET    | `/api/jobs/{id}`            | Get one job                           |
| PUT    | `/api/jobs/{id}`            | Update a job (reschedules if the schedule changed) |
| DELETE | `/api/jobs/{id}`            | Delete a job and its run history      |
| POST   | `/api/jobs/{id}/pause`       | Pause (disables scheduling)           |
| POST   | `/api/jobs/{id}/resume`      | Resume and recompute next run         |
| POST   | `/api/jobs/{id}/trigger`     | Run immediately, outside its schedule |
| GET    | `/api/jobs/{id}/runs`        | Execution history for a job           |
| GET    | `/api/runs/{id}`             | A single run's full output/error      |
| GET    | `/api/stats`                | Dashboard summary counts              |

## Job types

- **`dummy`** — simulates work with `asyncio.sleep(duration_seconds)`;
  supports `fail_probability` for exercising the retry path without any
  external dependency. Useful for demos and load-testing the scheduler
  itself.
- **`http_request`** — issues an HTTP request (`url`, `method`, optional
  `headers`/`body`) and fails the run if the response is a 4xx/5xx.
- **`shell_command`** — runs a shell command via `asyncio.create_subprocess_shell`,
  capturing stdout/stderr and failing on non-zero exit.

  <img width="1917" height="1017" alt="Screenshot 2026-07-12 230429" src="https://github.com/user-attachments/assets/971c41de-f095-4c3f-a43d-669a76e55caf" />
  <img width="1917" height="1057" alt="Screenshot 2026-07-12 230634" src="https://github.com/user-attachments/assets/0514752c-03d8-46f2-97dc-43672efa08c9" />

