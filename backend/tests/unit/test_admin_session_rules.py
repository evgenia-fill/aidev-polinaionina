"""Unit-тесты доменных правил админ-сессии (T-005).

Тесты написаны до реализации; первый прогон должен упасть
из-за отсутствия поведения, а не из-за ошибок фикстур.
"""

from datetime import UTC, datetime, timedelta

from app.core.security import hash_password, verify_password
from app.domain.admin_session import (
    Authenticator,
    LockoutPolicy,
    SessionPolicy,
)

FIXED_NOW = datetime(2026, 11, 27, 5, 0, tzinfo=UTC)
PASSWORD = "SecurePass123!"


def _auth(
    password_hash: str,
    *,
    failed_attempts: int = 0,
    locked_until: datetime | None = None,
    password: str = PASSWORD,
) -> object:
    return Authenticator(lambda: FIXED_NOW).authenticate(
        password=password,
        password_hash=password_hash,
        failed_attempts=failed_attempts,
        locked_until=locked_until,
    )


def test_hash_password_returns_argon2id():
    """НФТ-2: пароль хранится как argon2id-хэш."""
    hashed = hash_password(PASSWORD)
    assert hashed.startswith("$argon2id$")
    assert verify_password(PASSWORD, hashed) is True


def test_verify_password_wrong():
    hashed = hash_password(PASSWORD)
    assert verify_password("wrong", hashed) is False


def test_lockout_policy_five_attempts():
    """TC-A09: 5 попыток → блокировка на 15 минут."""
    assert LockoutPolicy.locked_until(5, FIXED_NOW) == FIXED_NOW + timedelta(
        minutes=15
    )


def test_lockout_policy_less_than_five_no_lockout():
    assert LockoutPolicy.locked_until(4, FIXED_NOW) is None


def test_session_policy_expires_in_30_minutes():
    """TC-A05: сессия живёт 30 минут с последней активности."""
    assert SessionPolicy.expires_at(FIXED_NOW) == FIXED_NOW + timedelta(minutes=30)


def test_four_failed_attempts_no_lockout():
    """TC-A06 (часть): до 5-й попытки блокировки нет."""
    password_hash = hash_password(PASSWORD)
    for attempt, expected in enumerate(range(1, 5), start=1):
        outcome = _auth(
            password_hash, failed_attempts=attempt - 1, password=f"wrong{attempt}"
        )
        assert outcome.success is False
        assert outcome.reason == "invalid_credentials"
        assert outcome.failed_attempts == expected
        assert outcome.locked_until is None


def test_fifth_failed_attempt_locks():
    """TC-A06: 5-я неверная попытка устанавливает locked_until."""
    password_hash = hash_password(PASSWORD)
    outcome = _auth(password_hash, failed_attempts=4, password="wrong")
    assert outcome.success is False
    assert outcome.reason == "invalid_credentials"
    assert outcome.failed_attempts == 5
    assert outcome.locked_until == FIXED_NOW + timedelta(minutes=15)


def test_locked_account_cannot_login():
    """TC-A07: вход заблокирован, пока locked_until > now."""
    password_hash = hash_password(PASSWORD)
    locked_until = FIXED_NOW + timedelta(minutes=1)
    outcome = _auth(
        password_hash, failed_attempts=5, locked_until=locked_until, password=PASSWORD
    )
    assert outcome.success is False
    assert outcome.reason == "locked"
    assert outcome.failed_attempts == 5
    assert outcome.locked_until == locked_until


def test_successful_login_resets_attempts():
    """TC-A08: успешный вход сбрасывает счётчик и блокировку."""
    password_hash = hash_password(PASSWORD)
    outcome = _auth(
        password_hash,
        failed_attempts=4,
        locked_until=FIXED_NOW - timedelta(minutes=1),
    )
    assert outcome.success is True
    assert outcome.reason is None
    assert outcome.failed_attempts == 0
    assert outcome.locked_until is None
