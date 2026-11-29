"""Репозиторий чтения карточки экскурсии."""

from __future__ import annotations

from sqlalchemy.orm import Session

from app.db.models import Excursion


def get_excursion_card(session: Session, excursion_id: int) -> Excursion | None:
    """Получить экскурсию со всеми связанными данными для карточки."""
    raise NotImplementedError
