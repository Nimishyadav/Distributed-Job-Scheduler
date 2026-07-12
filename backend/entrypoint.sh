#!/usr/bin/env bash
set -e

echo "Waiting for database..."
python - <<'PYEOF'
import asyncio
import sys
import time

from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine
from app.config import settings

async def wait():
    engine = create_async_engine(settings.database_url)
    for attempt in range(30):
        try:
            async with engine.connect() as conn:
                await conn.execute(text("SELECT 1"))
            break
        except Exception as exc:  # noqa: BLE001
            print(f"DB not ready ({exc}); retrying ({attempt + 1}/30)...")
            time.sleep(2)
    else:
        print("Database never became available", file=sys.stderr)
        sys.exit(1)
    await engine.dispose()

asyncio.run(wait())
PYEOF

echo "Running Alembic migrations..."
alembic upgrade head

echo "Starting application: $@"
exec "$@"
