"""Роутер карточки экскурсии."""

from __future__ import annotations

from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.clock import get_now
from app.db.repositories import excursion as repository
from app.db.session import get_session
from app.domain.excursion import (
    ExcursionCard,
    ExcursionUnavailableError,
    build_contacts,
    is_excursion_available,
)
from app.domain.rating import median_score
from app.domain.search import format_starts_at

router = APIRouter()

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


@router.get("/excursions/{excursion_id}")
def get_excursion(excursion_id: int, session: SessionDep, now: NowDep) -> dict[str, object]:
    """Карточка экскурсии."""
    card = repository.get_excursion_card(session, excursion_id)
    if card is None or not is_excursion_available(card.status, card.dates, now):
        raise ExcursionUnavailableError()

    return _build_card_response(card, now)
