"""Репозиторий чтения данных для сравнения экскурсий."""

from __future__ import annotations

from sqlalchemy.orm import Session

from app.domain.compare import CompareRow


def fetch_compare_rows(session: Session, ids: list[int]) -> list[CompareRow]:
    """Получить данные для сравнения по списку id."""
    raise NotImplementedError
