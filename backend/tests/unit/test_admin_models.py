"""Проверка структуры таблиц admin_user и admin_session.

Тесты написаны до реализации ограничений и индексов; первый прогон падает.
"""

from datetime import UTC, datetime, timedelta

import pytest
from app.db.models import AdminSession
from sqlalchemy import inspect
from sqlalchemy.exc import IntegrityError

from tests.conftest import make_admin_user


def test_admin_user_email_lower_unique_index(db_session):
    """Индекс admin_user_email_lower_uniq обеспечивает уникальность email."""
    make_admin_user(db_session, email="Admin@Demo.ru")
    make_admin_user(db_session, email="admin@demo.ru")

    with pytest.raises(IntegrityError):
        db_session.flush()


def test_admin_user_failed_attempts_check(db_session):
    """CHECK failed_attempts >= 0 отклоняет отрицательные значения."""
    make_admin_user(db_session, failed_attempts=-1)

    with pytest.raises(IntegrityError):
        db_session.flush()


def test_admin_session_expires_index(db_session):
    """Индекс admin_session_expires_idx присутствует."""
    make_admin_user(db_session)
    db_session.flush()
    engine = db_session.bind
    indexes = {idx["name"] for idx in inspect(engine).get_indexes("admin_session")}
    assert "admin_session_expires_idx" in indexes


def test_admin_session_foreign_key(db_session):
    """admin_session.admin_user_id — внешний ключ с ON DELETE CASCADE."""
    user = make_admin_user(db_session)
    db_session.flush()

    session = AdminSession(
        id="12345678-1234-1234-1234-123456789abc",
        admin_user_id=user.id,
        expires_at=datetime.now(UTC) + timedelta(minutes=30),
    )
    db_session.add(session)
    db_session.flush()

    db_session.delete(user)
    db_session.flush()

    assert db_session.query(AdminSession).count() == 0
