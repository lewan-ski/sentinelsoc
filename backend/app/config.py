"""Settings, read from environment variables. No secrets live in the code."""

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    database_url: str
    ingest_api_key: str | None


def get_settings() -> Settings:
    return Settings(
        database_url=os.getenv("DATABASE_URL", "sqlite:///./sentinelsoc.db"),
        # Live ingestion stays disabled until a key is set.
        ingest_api_key=os.getenv("INGEST_API_KEY") or None,
    )
