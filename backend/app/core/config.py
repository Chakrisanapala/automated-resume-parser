"""Application configuration for TalentIQ."""

from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parents[3]
UPLOADS_DIR = PROJECT_ROOT / "uploads"
DB_DIR = PROJECT_ROOT / "database"
DB_PATH = DB_DIR / "talentiq.db"
EVAL_DIR = PROJECT_ROOT / "evaluation"

ALLOWED_EXTENSIONS = {".pdf", ".docx", ".txt"}


class Settings(BaseSettings):
    """Runtime settings for TalentIQ."""

    model_config = SettingsConfigDict(
        env_file=str(PROJECT_ROOT / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "TalentIQ — Recruitment Intelligence & Career Analytics Platform"
    app_version: str = "3.0.0"
    talentiq_host: str = "127.0.0.1"
    talentiq_port: int = 8000
    talentiq_max_upload_mb: int = 10
    talentiq_log_level: str = "INFO"
    talentiq_gemini_model: str = "gemini-2.5-flash"


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached settings and ensure runtime directories exist."""
    UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
    DB_DIR.mkdir(parents=True, exist_ok=True)
    return Settings()


def get_gemini_api_key() -> str | None:
    """Read optional GEMINI_API_KEY from environment without logging or exposing it."""
    key = os.getenv("GEMINI_API_KEY", "").strip()
    return key or None
