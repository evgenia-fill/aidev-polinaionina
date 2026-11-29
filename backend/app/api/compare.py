"""Роутер сравнения экскурсий."""

from __future__ import annotations

from datetime import datetime
from typing import Annotated, cast

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.clock import get_now
from app.db.repositories import compare as repository
from app.db.session import get_session
from app.domain.compare import validate_compare_ids
from app.domain.excursion import is_excursion_available
from app.domain.rating import median_score
from app.domain.search import format_starts_at

router = APIRouter()

SessionDep = Annotated[Session, Depends(get_session)]
NowDep = Annotated[datetime, Depends(get_now)]

_REMOVED_MESSAGE = "Экскурсия снята с публикации и убрана из сравнения"


@router.get("/excursions/compare")
def get_compare(ids: str, session: SessionDep, now: NowDep) -> dict[str, object]:
    """Сравнение 2–4 экскурсий."""
    id_list = validate_compare_ids(ids)
    cards = repository.fetch_compare_rows(session, id_list)

    items: list[dict[str, object]] = []
    removed: list[dict[str, object]] = []

    for excursion_id, card in zip(id_list, cards, strict=False):
        if card is None or not is_excursion_available(card.status, card.dates, now):
            removed.append(
                {
                    "id": excursion_id,
                    "reason": "draft" if card is not None else "not_found",
                    "message": _REMOVED_MESSAGE,
                }
            )
            continue

        rating_value = median_score(card.review_scores)
        nearest = min(starts_at for starts_at in card.dates if starts_at > now)
        place_names = [cast(str, place["name"]) for place in card.places]

        items.append(
            {
                "id": card.excursion_id,
                "title": card.title,
                "price_rub": card.price_rub,
                "duration_hours": card.duration_hours,
                "has_meal": card.has_meal,
                "places": place_names,
                "rating": {
                    "value": rating_value,
                    "reviews_count": len(card.review_scores),
                },
                "nearest_date": {
                    "starts_at": format_starts_at(nearest, card.timezone),
                    "timezone": card.timezone,
                },
            }
        )

    return {"items": items, "removed": removed}
