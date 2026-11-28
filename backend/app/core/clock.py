"""Часы приложения.

`now` берётся только отсюда: тесты подменяют зависимость фиксированным моментом
(`docs/testing.md` §1), локальное время сервера не используется.
"""

from datetime import UTC, datetime


def get_now() -> datetime:
    """Текущий момент в UTC с часовым поясом."""
    return datetime.now(UTC)
