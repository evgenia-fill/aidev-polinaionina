"""Доменные правила сравнения экскурсий."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class CompareRow:
    """Строка данных для таблицы сравнения."""

    excursion_id: int
    title: str
    price_rub: int
    duration_hours: int
    has_meal: bool
    place_names: list[str]
    rating_value: float | None
    reviews_count: int
    nearest_starts_at: datetime
    timezone: str
    status: str


def validate_compare_ids(raw_ids: str) -> list[int]:
    """Разобрать и проверить список id для сравнения: 2–4 целых чисел (БП-5)."""
    raise NotImplementedError
