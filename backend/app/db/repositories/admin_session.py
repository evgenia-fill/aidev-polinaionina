"""Репозиторий для работы с admin_user и admin_session.

SQL-операции: поиск пользователя, создание/чтение/удаление/обновление сессии,
обновление счётчика неверных попыток.
"""

from uuid import UUID, uuid4

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import AdminSession, AdminUser


def find_user_by_email(session: Session, email: str) -> AdminUser | None:
    """Найти пользователя по email (регистронезависимо)."""
    raise NotImplementedError


def update_failed_attempts(
    session: Session,
    user_id: int,
    failed_attempts: int,
    locked_until: object,
) -> None:
    """Обновить счётчик попыток и время блокировки."""
    raise NotImplementedError


def create_session(session: Session, admin_user_id: int, now: object) -> UUID:
    """Создать сессию и вернуть её id."""
    raise NotImplementedError


def find_valid_session(session: Session, session_id: UUID, now: object) -> AdminSession | None:
    """Найти действующую сессию и обновить last_seen_at/expires_at."""
    raise NotImplementedError


def delete_session(session: Session, session_id: UUID) -> None:
    """Удалить сессию."""
    raise NotImplementedError
