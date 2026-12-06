"""Доменные правила входа администратора и сессии.

Модуль не знает SQL и HTTP: только блокировка, проверка пароля и сроки сессии.
Ожидания — `docs/api.md` §6, `docs/testing.md` §7.
"""

from dataclasses import dataclass
from datetime import datetime


LOCKOUT_MINUTES = 15
MAX_FAILED_ATTEMPTS = 5
SESSION_MAX_AGE_MINUTES = 30


@dataclass(frozen=True)
class AuthenticationOutcome:
    """Результат попытки аутентификации."""

    success: bool
    failed_attempts: int
    locked_until: datetime | None
    reason: str | None = None  # 'locked' | 'invalid_credentials'


class LockoutPolicy:
    """Правило блокировки входа после серии неверных попыток (ФТ-1)."""

    @staticmethod
    def locked_until(failed_attempts: int, now: datetime) -> datetime | None:
        """Вернуть время разблокировки, если попыток достаточно."""
        raise NotImplementedError


class SessionPolicy:
    """Правило срока действия сессии (ФТ-29)."""

    @staticmethod
    def expires_at(last_seen_at: datetime) -> datetime:
        """Вернуть момент истечения сессии."""
        raise NotImplementedError


class Authenticator:
    """Проверка email/пароля с учётом блокировки."""

    def __init__(self, get_now: callable) -> None:  # type: ignore[type-arg]
        self.get_now = get_now

    def authenticate(
        self,
        *,
        password: str,
        password_hash: str,
        failed_attempts: int,
        locked_until: datetime | None,
    ) -> AuthenticationOutcome:
        """Проверить пароль и вернуть результат с новым состоянием счётчика."""
        raise NotImplementedError
