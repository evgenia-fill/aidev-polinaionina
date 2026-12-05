"""Роутер карточки экскурсии."""

from __future__ import annotations

from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.api.search import NearestDateOut, RatingOut
from app.core.clock import get_now
from app.db.repositories import excursion as repository
from app.db.session import get_session
from app.domain.excursion import (
    ExcursionCard,
    ExcursionUnavailableError,
    build_contacts,
    is_published,
)
from app.domain.rating import median_score
from app.domain.search import format_starts_at

router = APIRouter()


class ContactOut(BaseModel):
    """Контакты агентства: только заполненные поля."""

    phone: str | None = None
    email: str | None = None
    website: str | None = None


class AgencyCardOut(BaseModel):
    """Агентство в карточке экскурсии."""

    id: int
    name: str
    contacts: ContactOut


class PlaceOut(BaseModel):
    """Место в карточке экскурсии."""

    id: int
    name: str
    position: int


class PhotoOut(BaseModel):
    """Фото в карточке экскурсии."""

    id: int
    url: str
    alt: str | None = None


class ReviewItemOut(BaseModel):
    """Один демонстрационный отзыв."""

    score: int
    text: str | None = None
    created_at: str


class ReviewsOut(BaseModel):
    """Блок отзывов с пометкой demo."""

    demo: bool
    items: list[ReviewItemOut]


class ExcursionCardOut(BaseModel):
    """Ответ `GET /excursions/{id}` по `api.md` §3."""

    id: int
    title: str
    status: str
    agency: AgencyCardOut
    description: str
    price_rub: int
    duration_hours: int
    has_meal: bool
    places: list[PlaceOut]
    dates: list[NearestDateOut]
    photos: list[PhotoOut]
    rating: RatingOut
    reviews: ReviewsOut

SessionDep = Annotated[Session, Depends(get_session)]
NowDep = Annotated[datetime, Depends(get_now)]


def _format_dates(dates: list[datetime], timezone: str) -> list[dict[str, object]]:
    return [
        {"starts_at": format_starts_at(starts_at, timezone), "timezone": timezone}
        for starts_at in dates
    ]


def _format_reviews(card: ExcursionCard, timezone: str) -> dict[str, object]:
    return {
        "demo": True,
        "items": [
            {
                "score": item.score,
                "text": item.text,
                "created_at": format_starts_at(item.created_at, timezone),
            }
            for item in card.review_items
        ],
    }


def _build_card_response(card: ExcursionCard, now: datetime) -> dict[str, object]:
    rating_value = median_score(card.review_scores)
    return {
        "id": card.excursion_id,
        "title": card.title,
        "status": card.status,
        "agency": {
            "id": card.agency_id,
            "name": card.agency_name,
            "contacts": build_contacts(card),
        },
        "description": card.description,
        "price_rub": card.price_rub,
        "duration_hours": card.duration_hours,
        "has_meal": card.has_meal,
        "places": card.places,
        "dates": _format_dates(card.dates, card.timezone),
        "photos": card.photos,
        "rating": {
            "value": rating_value,
            "reviews_count": len(card.review_scores),
        },
        "reviews": _format_reviews(card, card.timezone),
    }


@router.get("/excursions/{excursion_id}", response_model=ExcursionCardOut)
def get_excursion(excursion_id: int, session: SessionDep, now: NowDep) -> dict[str, object]:
    """Карточка экскурсии."""
    card = repository.get_excursion_card(session, excursion_id)
    if card is None or not is_published(card.status):
        raise ExcursionUnavailableError()

    return _build_card_response(card, now)
