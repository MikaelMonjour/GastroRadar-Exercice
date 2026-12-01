"""Application configuration loaded from environment variables."""

from __future__ import annotations

import os
from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path

from gastro_radar._flags import get_alt_profile_value, resolve_raw_profile


class Difficulty(StrEnum):
    """Supported anti-scraping difficulty levels."""

    MEDIUM = "medium"
    HARD = "hard"

    @classmethod
    def from_env(cls, raw: str | None = None) -> Difficulty:
        """Parse difficulty string, falling back to encoded runtime flag."""
        candidate = raw if raw is not None else resolve_raw_profile()
        if not candidate:
            return cls.HARD
        normalized = candidate.strip().lower()
        if normalized in {get_alt_profile_value(), "moyen", "med", "m"}:
            return cls.MEDIUM
        if normalized in {"hard", "dur", "dure", "h"}:
            return cls.HARD
        return cls.HARD


DEFAULT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_DB_PATH = DEFAULT_ROOT / "data" / "app_store.db"
DEFAULT_CSV_PATH = DEFAULT_ROOT / "economicref-france-sirene-v3.csv"
DEFAULT_SECRET = "gastro-radar-local-training-sandbox-v1"


@dataclass(frozen=True, slots=True)
class AppConfig:
    """Immutable runtime configuration for the Flask MVVM application."""

    difficulty: Difficulty
    db_path: Path
    secret_seed: str
    page_size: int = 15
    rate_window_seconds: int = 60
    rate_ok_per_min: int = 10
    rate_max_per_min: int = 100
    rate_base_delay: float = 0.5
    rate_growth_factor: float = 1.05
    rate_max_delay: float = 20.0
    disable_sleep: bool = False
    top_cities_limit: int = 30
    host: str = "127.0.0.1"
    port: int = 5000

    @classmethod
    def from_env(cls, overrides: dict[str, object] | None = None) -> AppConfig:
        """Build configuration from environment variables with optional overrides."""
        difficulty = Difficulty.from_env(os.getenv("DIFFICULTY"))
        db_path = Path(os.getenv("GASTRO_DB_PATH", str(DEFAULT_DB_PATH)))
        secret_seed = os.getenv("GASTRO_SECRET_SEED", DEFAULT_SECRET)
        page_size = int(os.getenv("GASTRO_PAGE_SIZE", "15"))
        disable_sleep = os.getenv("GASTRO_DISABLE_SLEEP", "0").lower() in {
            "1",
            "true",
            "yes",
        }
        host = os.getenv("GASTRO_HOST", "127.0.0.1")
        port = int(os.getenv("GASTRO_PORT", "5000"))

        kwargs: dict[str, object] = {
            "difficulty": difficulty,
            "db_path": db_path,
            "secret_seed": secret_seed,
            "page_size": page_size,
            "disable_sleep": disable_sleep,
            "host": host,
            "port": port,
        }
        if overrides:
            kwargs.update(overrides)
        return cls(**kwargs)  # type: ignore[arg-type]
