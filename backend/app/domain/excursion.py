"""Доменные правила карточки экскурсии."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from app.core.errors import ApiError


class ExcursionUnavailableError(ApiError):
    """Экскурсия не доступна для гостя (ФТ-31)."""

    status_code: int = 404
    code: str = "excursion_unavailable"
    message: str = "Экскурсия недоступна"


@dataclass(frozen=True)
class ReviewItem:
    """Один демонстрационный отзыв."""

    score: int
    text: str | None
    created_at: datetime


@dataclass(frozen=True)
class ExcursionCard:
    """Данные карточки экскурсии, собранные репозиторием."""

    excursion_id: int
    title: str
    status: str
    description: str
    price_rub: int
    duration_hours: int
    has_meal: bool
    agency_id: int
    agency_name: str
    agency_phone: str | None
    agency_email: str | None
    agency_website: str | None
    places: list[dict[str, object]]
    dates: list[datetime]
    photos: list[dict[str, object]]
    review_scores: list[int]
    review_items: list[ReviewItem]
    timezone: str


def is_published(status: str) -> bool:
    """Проверить, что экскурсия опубликована."""
    return status == "published"


def is_excursion_available(status: str, dates: list[datetime], now: datetime) -> bool:
    """Проверить видимость экскурсии в поиске.

    Правила:
    - статус published;
    - есть хотя бы одна будущая дата (БП-2, ФТ-2, ФТ-4).
    """
    if not is_published(status):
        return False
    return any(starts_at > now for starts_at in dates)


def build_contacts(card: ExcursionCard) -> dict[str, str]:
    """Контакты агентства: только заполненные поля (ФТ-16, БП-9)."""
    contacts: dict[str, str] = {}
    if card.agency_phone:
        contacts["phone"] = card.agency_phone
    if card.agency_email:
        contacts["email"] = card.agency_email
    if card.agency_website:
        contacts["website"] = card.agency_website
    return contacts
