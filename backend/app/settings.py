"""Runtime settings, read from environment variables (or a local ``.env`` file)."""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # SQLite is the zero-setup default; docker compose points this at PostgreSQL.
    # Both run the same code and migrations (see docs/adr/0003-database.md).
    database_url: str = "sqlite:///./data/app.db"

    cors_origins: list[str] = ["http://localhost:5173"]

    # When true, configurations are checked against the dataset's real field list.
    field_validation: bool = True
    field_catalog_ttl_seconds: int = 3600

    # Convenient for local runs and tests. In production, run `alembic upgrade head`
    # as a separate deploy step so several API instances never race on migrations.
    auto_migrate: bool = True


@lru_cache
def get_settings() -> Settings:
    return Settings()
