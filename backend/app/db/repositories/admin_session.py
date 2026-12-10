"""Репозиторий для работы с admin_user и admin_session.

SQL-операции: поиск пользователя, создание/чтение/удаление/обновление сессии,
обновление счётчика неверных попыток.
"""

from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.models import AdminSession, AdminUser
from app.domain.admin_session import SessionPolicy


def find_user_by_email(session: Session, email: str) -> AdminUser | None:
    """Найти пользователя по email (регистронезависимо)."""
    stmt = select(AdminUser).where(func.lower(AdminUser.email) == email.lower())
    return session.scalar(stmt)


def update_failed_attempts(
    session: Session,
    user_id: int,
    failed_attempts: int,
    locked_until: datetime | None,
) -> None:
    """Обновить счётчик попыток и время блокировки."""
    user = session.get(AdminUser, user_id)
    if user is None:
        return
    user.failed_attempts = failed_attempts
    user.locked_until = locked_until
    session.flush()


def create_session(session: Session, admin_user_id: int, now: datetime) -> UUID:
    """Создать сессию и вернуть её id."""
    session_id = uuid4()
    admin_session = AdminSession(
        id=session_id,
        admin_user_id=admin_user_id,
        last_seen_at=now,
        expires_at=SessionPolicy.expires_at(now),
    )
    session.add(admin_session)
    session.flush()
    return session_id


def find_valid_session(session: Session, session_id: UUID, now: datetime) -> AdminSession | None:
    """Найти действующую сессию и обновить last_seen_at/expires_at."""
    stmt = select(AdminSession).where(
        AdminSession.id == session_id,
        AdminSession.expires_at > now,
    )
    admin_session = session.scalar(stmt)
    if admin_session is None:
        return None
    admin_session.last_seen_at = now
    admin_session.expires_at = SessionPolicy.expires_at(now)
    session.flush()
    return admin_session


def delete_session(session: Session, session_id: UUID) -> None:
    """Удалить сессию."""
    admin_session = session.get(AdminSession, session_id)
    if admin_session is not None:
        session.delete(admin_session)
        session.flush()
