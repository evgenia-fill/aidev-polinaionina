"""SQL админ-экскурсий (Б-5): CRUD, места, даты, фото, публикация.

Здесь и только здесь собираются запросы. Удаления экскурсий нет (`spec.md` §6).
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.db.models import (
    Agency,
    City,
    Excursion,
    ExcursionDate,
    ExcursionPlace,
    Photo,
    Place,
)


@dataclass(frozen=True)
class AdminExcursionRow:
    """Строка списка экскурсий администратора (А-2)."""

    id: int
    title: str
    agency_id: int
    agency_name: str
    status: str
    price_rub: int
    duration_hours: int
    nearest_starts_at: datetime | None


def list_excursions(session: Session, now: datetime) -> list[AdminExcursionRow]:
    nearest = (
        select(func.min(ExcursionDate.starts_at))
        .where(
            ExcursionDate.excursion_id == Excursion.id,
            ExcursionDate.starts_at > now,
        )
        .correlate(Excursion)
        .scalar_subquery()
    )
    statement = (
        select(
            Excursion.id,
            Excursion.title,
            Agency.id.label("agency_id"),
            Agency.name.label("agency_name"),
            Excursion.status,
            Excursion.price_rub,
            Excursion.duration_hours,
            nearest.label("nearest_starts_at"),
        )
        .join(Agency, Agency.id == Excursion.agency_id)
        .order_by(Excursion.id)
    )
    rows = session.execute(statement).all()
    return [
        AdminExcursionRow(
            id=row.id,
            title=row.title,
            agency_id=row.agency_id,
            agency_name=row.agency_name,
            status=row.status,
            price_rub=row.price_rub,
            duration_hours=row.duration_hours,
            nearest_starts_at=row.nearest_starts_at,
        )
        for row in rows
    ]


def get_excursion(session: Session, excursion_id: int) -> Excursion | None:
    return session.get(Excursion, excursion_id)


def get_agency(session: Session, agency_id: int) -> Agency | None:
    return session.get(Agency, agency_id)


def create_excursion(
    session: Session,
    *,
    agency_id: int,
    title: str,
    description: str,
    price_rub: int,
    duration_hours: int,
    has_meal: bool,
    place_ids: Sequence[int],
    dates: Sequence[datetime],
    now: datetime,
) -> Excursion:
    excursion = Excursion(
        agency_id=agency_id,
        title=title,
        description=description,
        price_rub=price_rub,
        duration_hours=duration_hours,
        has_meal=has_meal,
        status="draft",
        created_at=now,
        updated_at=now,
    )
    session.add(excursion)
    session.flush()
    _replace_places(session, excursion.id, place_ids)
    _replace_dates(session, excursion.id, dates)
    session.flush()
    return excursion


def update_excursion(
    session: Session,
    excursion: Excursion,
    *,
    fields: dict[str, object],
    place_ids: Sequence[int] | None,
    dates: Sequence[datetime] | None,
    now: datetime,
) -> Excursion:
    for key, value in fields.items():
        setattr(excursion, key, value)
    excursion.updated_at = now
    if place_ids is not None:
        _replace_places(session, excursion.id, place_ids)
    if dates is not None:
        _replace_dates(session, excursion.id, dates)
    session.flush()
    return excursion


def set_status(
    session: Session, excursion: Excursion, status: str, now: datetime
) -> Excursion:
    excursion.status = status
    excursion.updated_at = now
    excursion.published_at = now if status == "published" else None
    session.flush()
    return excursion


def place_ids_of(session: Session, excursion_id: int) -> list[int]:
    rows = session.execute(
        select(ExcursionPlace.place_id)
        .where(ExcursionPlace.excursion_id == excursion_id)
        .order_by(ExcursionPlace.position)
    ).all()
    return [row.place_id for row in rows]


def dates_of(session: Session, excursion_id: int) -> list[datetime]:
    rows = session.execute(
        select(ExcursionDate.starts_at)
        .where(ExcursionDate.excursion_id == excursion_id)
        .order_by(ExcursionDate.starts_at)
    ).all()
    return [row.starts_at for row in rows]


def photo_count(session: Session, excursion_id: int) -> int:
    return int(
        session.execute(
            select(func.count(Photo.id)).where(Photo.excursion_id == excursion_id)
        ).scalar_one()
    )


def photos_of(session: Session, excursion_id: int) -> list[Photo]:
    rows = session.execute(
        select(Photo)
        .where(Photo.excursion_id == excursion_id)
        .order_by(Photo.position)
    ).scalars().all()
    return list(rows)


def add_photo(
    session: Session, excursion_id: int, *, url: str, alt: str | None
) -> Photo:
    position = photo_count(session, excursion_id) + 1
    photo = Photo(
        excursion_id=excursion_id, url=url, alt=alt, position=position
    )
    session.add(photo)
    session.flush()
    return photo


def get_photo(session: Session, photo_id: int) -> Photo | None:
    return session.get(Photo, photo_id)


def delete_photo(session: Session, photo: Photo) -> None:
    session.delete(photo)
    session.flush()


def city_ids_for_places(session: Session, place_ids: Sequence[int]) -> set[int]:
    """Города переданных мест: инвариант «все места одной экскурсии — один город»."""
    if not place_ids:
        return set()
    rows = session.execute(
        select(Place.city_id).where(Place.id.in_(list(place_ids)))
    ).all()
    return {row.city_id for row in rows}


def place_ids_exist(session: Session, place_ids: Sequence[int]) -> bool:
    if not place_ids:
        return True
    found = session.execute(
        select(func.count(Place.id)).where(Place.id.in_(list(place_ids)))
    ).scalar_one()
    return int(found) == len(set(place_ids))


def city_timezone_for_excursion(session: Session, excursion_id: int) -> str:
    timezone = (
        session.execute(
            select(City.timezone)
            .select_from(ExcursionPlace)
            .join(Place, Place.id == ExcursionPlace.place_id)
            .join(City, City.id == Place.city_id)
            .where(ExcursionPlace.excursion_id == excursion_id)
            .limit(1)
        ).scalar_one_or_none()
    )
    return timezone or "UTC"


def _replace_places(
    session: Session, excursion_id: int, place_ids: Sequence[int]
) -> None:
    session.execute(
        delete(ExcursionPlace).where(ExcursionPlace.excursion_id == excursion_id)
    )
    seen: set[int] = set()
    position = 0
    for place_id in place_ids:
        if place_id in seen:
            continue
        seen.add(place_id)
        position += 1
        session.add(
            ExcursionPlace(
                excursion_id=excursion_id, place_id=place_id, position=position
            )
        )


def _replace_dates(
    session: Session, excursion_id: int, dates: Sequence[datetime]
) -> None:
    session.execute(
        delete(ExcursionDate).where(ExcursionDate.excursion_id == excursion_id)
    )
    for starts_at in sorted(set(dates)):
        session.add(ExcursionDate(excursion_id=excursion_id, starts_at=starts_at))
