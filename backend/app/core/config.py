"""Настройки приложения из переменных окружения.

Секретов в репозитории нет: DSN приходит из окружения, значение по умолчанию
не содержит пароля и годится только для локального запуска без пароля.
"""

import os
from dataclasses import dataclass

DEFAULT_DATABASE_URL = "postgresql+psycopg://tropa@localhost:5433/tropa"


@dataclass(frozen=True)
class Settings:
    """Настройки, которые нужны приложению."""

    database_url: str

    @classmethod
    def from_env(cls) -> "Settings":
        return cls(database_url=os.environ.get("DATABASE_URL", DEFAULT_DATABASE_URL))


def get_settings() -> Settings:
    """Прочитать настройки из окружения."""
    return Settings.from_env()
