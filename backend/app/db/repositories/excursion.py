"""Репозиторий чтения карточки экскурсии."""

from __future__ import annotations

from sqlalchemy.orm import Session

from app.db.models import (
    Agency,
    City,
    Excursion,
    ExcursionDate,
    ExcursionPlace,
    Photo,
    Place,
    Review,
)
from app.domain.excursion import ExcursionCard, ReviewItem


def get_excursion_card(session: Session, excursion_id: int) -> ExcursionCard | None:
    """Получить экскурсию со всеми связанными данными для карточки."""
    excursion = session.get(Excursion, excursion_id)
    if excursion is None:
        return None

    agency = session.get(Agency, excursion.agency_id)
    if agency is None:
        return None

    places_rows = (
        session.query(Place.id, Place.name, ExcursionPlace.position)
        .join(ExcursionPlace, Place.id == ExcursionPlace.place_id)
        .filter(ExcursionPlace.excursion_id == excursion_id)
        .order_by(ExcursionPlace.position)
        .all()
    )
    if not places_rows:
        return None

    timezone = (
        session.query(City.timezone)
        .join(Place, Place.city_id == City.id)
        .filter(Place.id == places_rows[0].id)
        .scalar()
    ) or "UTC"

    dates_rows = (
        session.query(ExcursionDate.starts_at)
        .filter(ExcursionDate.excursion_id == excursion_id)
        .order_by(ExcursionDate.starts_at)
        .all()
    )

    photos_rows = (
        session.query(Photo.id, Photo.url, Photo.alt)
        .filter(Photo.excursion_id == excursion_id)
        .order_by(Photo.position)
        .all()
    )

    reviews = (
        session.query(Review)
        .filter(Review.excursion_id == excursion_id)
        .order_by(Review.created_at)
        .all()
    )

    return ExcursionCard(
        excursion_id=excursion.id,
        title=excursion.title,
        status=excursion.status,
        description=excursion.description,
        price_rub=excursion.price_rub,
        duration_hours=excursion.duration_hours,
        has_meal=excursion.has_meal,
        agency_id=agency.id,
        agency_name=agency.name,
        agency_phone=agency.phone,
        agency_email=agency.email,
        agency_website=agency.website,
        places=[{"id": row.id, "name": row.name, "position": row.position} for row in places_rows],
        dates=[row.starts_at for row in dates_rows],
        photos=[{"id": row.id, "url": row.url, "alt": row.alt} for row in photos_rows],
        review_scores=[review.score for review in reviews],
        review_items=[
            ReviewItem(score=review.score, text=review.text, created_at=review.created_at)
            for review in reviews
        ],
        timezone=timezone,
    )
