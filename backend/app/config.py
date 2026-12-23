"""Settings, read from environment variables. No secrets live in the code."""

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    database_url: str
    ingest_api_key: str | None
    ai_summaries: bool
    ai_allow_live_data: bool
    ai_model: str


def _flag(name: str) -> bool:
    return os.getenv(name, "").strip().lower() in ("1", "true", "yes")


def get_settings() -> Settings:
    return Settings(
        database_url=os.getenv("DATABASE_URL", "sqlite:///./sentinelsoc.db"),
        # Live ingestion stays disabled until a key is set.
        ingest_api_key=os.getenv("INGEST_API_KEY") or None,
        # AI is opt-in, and live data needs a second opt-in before it leaves this machine.
        ai_summaries=_flag("AI_SUMMARIES"),
        ai_allow_live_data=_flag("AI_ALLOW_LIVE_DATA"),
        ai_model=os.getenv("AI_MODEL") or "claude-opus-5-6",
    )
