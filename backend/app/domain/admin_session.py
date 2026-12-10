"""Доменные правила входа администратора и сессии.

Модуль не знает SQL и HTTP: только блокировка, проверка пароля и сроки сессии.
Ожидания — `docs/api.md` §6, `docs/testing.md` §7.
"""

from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Protocol

from app.core.security import verify_password

LOCKOUT_MINUTES = 15
MAX_FAILED_ATTEMPTS = 5
SESSION_MAX_AGE_MINUTES = 30


class _NowProvider(Protocol):
    def __call__(self) -> datetime: ...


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
        if failed_attempts < MAX_FAILED_ATTEMPTS:
            return None
        return now + timedelta(minutes=LOCKOUT_MINUTES)


class SessionPolicy:
    """Правило срока действия сессии (ФТ-29)."""

    @staticmethod
    def expires_at(last_seen_at: datetime) -> datetime:
        """Вернуть момент истечения сессии."""
        return last_seen_at + timedelta(minutes=SESSION_MAX_AGE_MINUTES)


class Authenticator:
    """Проверка email/пароля с учётом блокировки."""

    def __init__(self, get_now: _NowProvider) -> None:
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
        now = self.get_now()
        if locked_until is not None and locked_until > now:
            return AuthenticationOutcome(
                success=False,
                failed_attempts=failed_attempts,
                locked_until=locked_until,
                reason="locked",
            )

        if verify_password(password, password_hash):
            return AuthenticationOutcome(
                success=True,
                failed_attempts=0,
                locked_until=None,
            )

        new_failed_attempts = failed_attempts + 1
        new_locked_until = LockoutPolicy.locked_until(new_failed_attempts, now)
        return AuthenticationOutcome(
            success=False,
            failed_attempts=new_failed_attempts,
            locked_until=new_locked_until,
            reason="invalid_credentials",
        )
