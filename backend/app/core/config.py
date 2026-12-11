"""Настройки приложения из переменных окружения.

Секретов в репозитории нет: DSN приходит из окружения, значение по умолчанию
не содержит пароля и годится только для локального запуска без пароля.
"""

import os
from dataclasses import dataclass
from pathlib import Path

DEFAULT_DATABASE_URL = "postgresql+psycopg://tropa@localhost:5433/tropa"
_DEFAULT_UPLOADS_DIR = Path(__file__).resolve().parent.parent.parent / "uploads"


@dataclass(frozen=True)
class Settings:
    """Настройки, которые нужны приложению."""

    database_url: str
    uploads_dir: Path
    uploads_base_url: str

    @classmethod
    def from_env(cls) -> "Settings":
        uploads_dir = Path(os.environ.get("UPLOADS_DIR", _DEFAULT_UPLOADS_DIR))
        return cls(
            database_url=os.environ.get("DATABASE_URL", DEFAULT_DATABASE_URL),
            uploads_dir=uploads_dir,
            uploads_base_url=os.environ.get("UPLOADS_BASE_URL", "/uploads"),
        )


def get_settings() -> Settings:
    """Прочитать настройки из окружения."""
    return Settings.from_env()
