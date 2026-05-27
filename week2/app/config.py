"""Centralized application configuration (Exercise 3 refactor).

All runtime configuration (database path, Ollama model name) is read from
environment variables here so the rest of the app can stay declarative.
``.env`` files are honoured via ``python-dotenv``.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()


APP_DIR = Path(__file__).resolve().parent
PACKAGE_DIR = APP_DIR.parent
DEFAULT_DATA_DIR = PACKAGE_DIR / "data"
DEFAULT_DB_PATH = DEFAULT_DATA_DIR / "app.db"

DEFAULT_OLLAMA_MODEL = "llama3.2:3b"


@dataclass(frozen=True)
class Settings:
    """Immutable runtime settings.

    Resolved once via :func:`get_settings` and cached for the lifetime of the
    process so all callers see a single coherent configuration.
    """

    database_path: Path
    ollama_model: str

    @property
    def data_dir(self) -> Path:
        return self.database_path.parent


def _resolve_database_path() -> Path:
    raw = os.getenv("DATABASE_PATH")
    if raw:
        return Path(raw).expanduser().resolve()
    return DEFAULT_DB_PATH


def _resolve_ollama_model() -> str:
    return os.getenv("OLLAMA_MODEL", DEFAULT_OLLAMA_MODEL)


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings(
        database_path=_resolve_database_path(),
        ollama_model=_resolve_ollama_model(),
    )
