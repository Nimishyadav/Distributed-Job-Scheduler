"""
Central application configuration.

All settings are sourced from environment variables (with sane local
defaults) so the same code runs unmodified inside Docker Compose, in CI,
or on a developer's machine.
"""
from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # --- Database -----------------------------------------------------
    database_url: str = (
        "postgresql+asyncpg://scheduler:scheduler@localhost:5432/scheduler"
    )

    # --- API ------------------------------------------------------------
    api_title: str = "Distributed Job Scheduler"
    api_version: str = "1.0.0"
    cors_origins: list[str] = ["http://localhost:5173", "http://localhost:3000"]

    # --- Worker ----------------------------------------------------------
    worker_poll_interval_seconds: float = 2.0
    worker_batch_size: int = 5
    worker_id: str = "worker-local"
    job_default_timeout_seconds: int = 30
    job_max_retries_default: int = 3
    job_retry_backoff_base_seconds: float = 5.0

    @property
    def sync_database_url(self) -> str:
        """Alembic (and psycopg2) need a plain, non-async DSN."""
        return self.database_url.replace("+asyncpg", "")


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
