"""Репозиторий чтения данных для сравнения экскурсий."""

from __future__ import annotations

from sqlalchemy.orm import Session

from app.db.repositories.excursion import get_excursion_card
from app.domain.excursion import ExcursionCard


def fetch_compare_rows(session: Session, ids: list[int]) -> list[ExcursionCard | None]:
    """Получить карточки экскурсий по списку id (None, если экскурсия не найдена)."""
    return [get_excursion_card(session, excursion_id) for excursion_id in ids]
