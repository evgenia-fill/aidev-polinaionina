"""SQL фичи «Поиск и фильтры» (`docs/data-model.md` §3.3).

Здесь и только здесь собираются запросы. Роутер и домен SQL не знают.
Все операции — чтение; запись в таблицы каталога фича не делает.
"""

from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import ColumnElement, Date, Numeric, cast, func, select
from sqlalchemy.orm import Session

from app.db.models import (
    Agency,
    City,
    Country,
    Excursion,
    ExcursionDate,
    ExcursionPlace,
    Photo,
    Place,
    Review,
)
from app.domain.search import PER_PAGE, SearchQuery


@dataclass(frozen=True)
class IdName:
    """Пара «идентификатор — название» для справочников."""

    id: int
    name: str


@dataclass(frozen=True)
class CityRow:
    id: int
    name: str
    timezone: str


@dataclass(frozen=True)
class ExcursionRow:
    """Строка карточки списка (ФТ-7)."""

    id: int
    title: str
    agency_id: int
    agency_name: str
    price_rub: int
    duration_hours: int
    rating_value: Decimal | None
    reviews_count: int
    nearest_starts_at: datetime
    timezone: str
    photo_url: str | None


def fetch_countries(session: Session) -> list[IdName]:
    rows = session.execute(
        select(Country.id, Country.name).order_by(Country.name, Country.id)
    ).all()
    return [IdName(id=row.id, name=row.name) for row in rows]


def fetch_cities(session: Session, country_id: int) -> list[CityRow]:
    rows = session.execute(
        select(City.id, City.name, City.timezone)
        .where(City.country_id == country_id)
        .order_by(City.name, City.id)
    ).all()
    return [CityRow(id=row.id, name=row.name, timezone=row.timezone) for row in rows]


def fetch_places(session: Session, city_id: int) -> list[IdName]:
    rows = session.execute(
        select(Place.id, Place.name)
        .where(Place.city_id == city_id)
        .order_by(Place.name, Place.id)
    ).all()
    return [IdName(id=row.id, name=row.name) for row in rows]


def fetch_agencies(session: Session) -> list[IdName]:
    rows = session.execute(
        select(Agency.id, Agency.name).order_by(Agency.name, Agency.id)
    ).all()
    return [IdName(id=row.id, name=row.name) for row in rows]


def fetch_excursions(
    session: Session, query: SearchQuery, now: datetime
) -> tuple[list[ExcursionRow], int]:
    """Страница экскурсий и общее количество по тем же фильтрам (ФТ-9)."""
    conditions: list[ColumnElement[bool]] = [
        Excursion.status == "published",
        _has_future_date(now),
        _includes_place(query.place_id),
    ]
    if query.agency_id is not None:
        conditions.append(Excursion.agency_id == query.agency_id)
    if query.price_from is not None:
        conditions.append(Excursion.price_rub >= query.price_from)
    if query.price_to is not None:
        conditions.append(Excursion.price_rub <= query.price_to)
    if query.date is not None:
        conditions.append(_matches_calendar_date(query.date, now))

    city_timezone = _city_timezone()
    rating_value = cast(_rating_median(), Numeric(3, 1))
    reviews_count = _reviews_count()
    nearest_starts_at = _nearest_starts_at(now)
    photo_url = _cover_photo()

    statement = (
        select(
            Excursion.id,
            Excursion.title,
            Agency.id.label("agency_id"),
            Agency.name.label("agency_name"),
            Excursion.price_rub,
            Excursion.duration_hours,
            rating_value.label("rating_value"),
            reviews_count.label("reviews_count"),
            nearest_starts_at.label("nearest_starts_at"),
            city_timezone.label("timezone"),
            photo_url.label("photo_url"),
        )
        .join(Agency, Agency.id == Excursion.agency_id)
        .where(*conditions)
    )

    if query.sort == "nearest_date":
        statement = statement.order_by(nearest_starts_at, Excursion.title, Excursion.id)
    elif query.sort == "rating":
        statement = statement.order_by(
            rating_value.desc().nulls_last(), Excursion.title, Excursion.id
        )
    else:
        statement = statement.order_by(
            Excursion.price_rub, Excursion.title, Excursion.id
        )

    statement = statement.limit(PER_PAGE).offset((query.page - 1) * PER_PAGE)
    rows = session.execute(statement).all()

    total = session.execute(
        select(func.count()).select_from(Excursion).where(*conditions)
    ).scalar_one()

    items = [
        ExcursionRow(
            id=row.id,
            title=row.title,
            agency_id=row.agency_id,
            agency_name=row.agency_name,
            price_rub=row.price_rub,
            duration_hours=row.duration_hours,
            rating_value=row.rating_value,
            reviews_count=int(row.reviews_count),
            nearest_starts_at=row.nearest_starts_at,
            timezone=row.timezone,
            photo_url=row.photo_url,
        )
        for row in rows
    ]
    return items, int(total)


def _has_future_date(now: datetime) -> ColumnElement[bool]:
    return (
        select(ExcursionDate.id)
        .where(
            ExcursionDate.excursion_id == Excursion.id,
            ExcursionDate.starts_at > now,
        )
        .correlate(Excursion)
        .exists()
    )


def _includes_place(place_id: int) -> ColumnElement[bool]:
    return (
        select(ExcursionPlace.excursion_id)
        .where(
            ExcursionPlace.excursion_id == Excursion.id,
            ExcursionPlace.place_id == place_id,
        )
        .correlate(Excursion)
        .exists()
    )


def _matches_calendar_date(day: date, now: datetime) -> ColumnElement[bool]:
    local_date = cast(
        func.timezone(_city_timezone(), ExcursionDate.starts_at), Date
    )
    return (
        select(ExcursionDate.id)
        .where(
            ExcursionDate.excursion_id == Excursion.id,
            ExcursionDate.starts_at > now,
            local_date == day,
        )
        .correlate(Excursion)
        .exists()
    )


def _city_timezone() -> ColumnElement[str]:
    """Пояс города экскурсии: все места одной экскурсии в одном городе."""
    return (
        select(City.timezone)
        .select_from(ExcursionPlace)
        .join(Place, Place.id == ExcursionPlace.place_id)
        .join(City, City.id == Place.city_id)
        .where(ExcursionPlace.excursion_id == Excursion.id)
        .limit(1)
        .correlate(Excursion)
        .scalar_subquery()
    )


def _rating_median() -> ColumnElement[float]:
    return (
        select(func.percentile_cont(0.5).within_group(Review.score))
        .where(Review.excursion_id == Excursion.id)
        .correlate(Excursion)
        .scalar_subquery()
    )


def _reviews_count() -> ColumnElement[int]:
    return (
        select(func.count(Review.id))
        .where(Review.excursion_id == Excursion.id)
        .correlate(Excursion)
        .scalar_subquery()
    )


def _nearest_starts_at(now: datetime) -> ColumnElement[datetime]:
    return (
        select(func.min(ExcursionDate.starts_at))
        .where(
            ExcursionDate.excursion_id == Excursion.id,
            ExcursionDate.starts_at > now,
        )
        .correlate(Excursion)
        .scalar_subquery()
    )


def _cover_photo() -> ColumnElement[str]:
    return (
        select(Photo.url)
        .where(Photo.excursion_id == Excursion.id)
        .order_by(Photo.position)
        .limit(1)
        .correlate(Excursion)
        .scalar_subquery()
    )
