"""Доменные правила карточки экскурсии."""

from __future__ import annotations

from datetime import datetime


class ExcursionUnavailableError(Exception):
    """Экскурсия не доступна для гостя."""


def is_excursion_available(status: str, dates: list[datetime], now: datetime) -> bool:
    """Проверить, что экскурсию может видеть гость.

    Правила:
    - статус published;
    - есть хотя бы одна будущая дата (БП-2, ФТ-2, ФТ-4).
    """
    raise NotImplementedError


def mark_demo_reviews(reviews: list[dict[str, object]]) -> dict[str, object]:
    """Обозначить отзывы как демонстрационные (БП-12, ФТ-32)."""
    raise NotImplementedError
