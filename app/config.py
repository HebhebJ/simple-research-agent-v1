"""Configuration loading for the research agent."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

try:
    from dotenv import load_dotenv
except ImportError:  # pragma: no cover - handled by dependency install
    load_dotenv = None


def _get_int(name: str, default: int) -> int:
    raw = os.getenv(name, str(default))
    try:
        value = int(raw)
    except ValueError as exc:
        raise ValueError(f"Environment variable {name} must be an integer.") from exc
    if value <= 0:
        raise ValueError(f"Environment variable {name} must be > 0.")
    return value


@dataclass(slots=True)
class Settings:
    llm_provider: str
    llm_api_key: str
    llm_model: str
    llm_base_url: str
    llm_timeout_seconds: int
    max_steps: int
    max_search_results: int
    request_timeout_seconds: int
    output_dir: Path
    log_level: str


def load_settings() -> Settings:
    """Load application settings from environment variables."""
    project_root = Path(__file__).resolve().parents[1]
    if load_dotenv is not None:
        load_dotenv(dotenv_path=project_root / ".env")

    llm_provider = os.getenv("LLM_PROVIDER", "moonshot").strip().lower()
    llm_api_key = os.getenv("MOONSHOT_API_KEY", "").strip()
    if not llm_api_key:
        raise ValueError("MOONSHOT_API_KEY is required.")

    raw_output_dir = Path(os.getenv("OUTPUT_DIR", "outputs")).expanduser()
    if raw_output_dir.is_absolute():
        output_dir = raw_output_dir.resolve()
    else:
        output_dir = (project_root / raw_output_dir).resolve()
    log_level = os.getenv("LOG_LEVEL", "INFO").upper()
    allowed_levels = {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}
    if log_level not in allowed_levels:
        raise ValueError(f"LOG_LEVEL must be one of {sorted(allowed_levels)}.")

    return Settings(
        llm_provider=llm_provider,
        llm_api_key=llm_api_key,
        llm_model=os.getenv("LLM_MODEL", "kimi-k2.5"),
        llm_base_url=os.getenv("LLM_BASE_URL", "https://api.moonshot.ai/v1"),
        llm_timeout_seconds=_get_int("LLM_TIMEOUT_SECONDS", 60),
        max_steps=_get_int("MAX_STEPS", 6),
        max_search_results=_get_int("MAX_SEARCH_RESULTS", 5),
        request_timeout_seconds=_get_int("REQUEST_TIMEOUT_SECONDS", 15),
        output_dir=output_dir,
        log_level=log_level,
    )
