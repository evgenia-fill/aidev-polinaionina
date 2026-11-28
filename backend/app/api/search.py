"""Роутер фичи «Поиск и фильтры»: `api.md` §1.2 и §2.

Роутер только разбирает параметры, вызывает домен и репозиторий и отдаёт
Pydantic-модели. Бизнес-правил и SQL здесь нет.
"""

from collections.abc import Mapping
from datetime import datetime
from typing import Annotated, TypeVar

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, ValidationError, field_validator
from sqlalchemy.orm import Session

from app.core.clock import get_now
from app.core.errors import GENERIC_MESSAGE, DomainValidationError, FieldError
from app.db.repositories import search as repository
from app.db.session import get_session
from app.domain.search import (
    PER_PAGE,
    SearchQuery,
    format_starts_at,
    parse_positive_int,
)

router = APIRouter()

SessionDep = Annotated[Session, Depends(get_session)]
NowDep = Annotated[datetime, Depends(get_now)]

ModelT = TypeVar("ModelT", bound=BaseModel)


class CountryOut(BaseModel):
    id: int
    name: str


class CountryListOut(BaseModel):
    items: list[CountryOut]


class CityOut(BaseModel):
    id: int
    name: str
    timezone: str


class CityListOut(BaseModel):
    items: list[CityOut]


class PlaceListOut(BaseModel):
    items: list[CountryOut]


class AgencyOut(BaseModel):
    id: int
    name: str


class AgencyListOut(BaseModel):
    items: list[AgencyOut]


class AgencyRefOut(BaseModel):
    id: int
    name: str


class RatingOut(BaseModel):
    value: float | None
    reviews_count: int


class NearestDateOut(BaseModel):
    starts_at: str
    timezone: str


class ExcursionItemOut(BaseModel):
    id: int
    title: str
    agency: AgencyRefOut
    price_rub: int
    duration_hours: int
    rating: RatingOut
    nearest_date: NearestDateOut
    photo_url: str | None


class QueryEchoOut(BaseModel):
    place_id: int
    date: str | None
    agency_id: int | None
    price_from: int | None
    price_to: int | None
    sort: str
    page: int


class ExcursionPageOut(BaseModel):
    query: QueryEchoOut
    total: int
    page: int
    per_page: int
    items: list[ExcursionItemOut]


class _CountryIdQuery(BaseModel):
    country_id: int

    @field_validator("country_id", mode="before")
    @classmethod
    def _validate_country_id(cls, value: object) -> int:
        return parse_positive_int(value, "country_id", GENERIC_MESSAGE)


class _CityIdQuery(BaseModel):
    city_id: int

    @field_validator("city_id", mode="before")
    @classmethod
    def _validate_city_id(cls, value: object) -> int:
        return parse_positive_int(value, "city_id", GENERIC_MESSAGE)


def _validated(model: type[ModelT], raw: Mapping[str, str]) -> ModelT:
    """Проверить параметры запроса и вернуть модель или ошибку `api.md` §0."""
    try:
        return model.model_validate(raw)
    except ValidationError as exc:
        fields = [
            FieldError(field=_field_name(error.get("loc", ())), message=GENERIC_MESSAGE)
            for error in exc.errors()
        ]
        raise DomainValidationError(fields) from exc


def _field_name(location: object) -> str:
    if isinstance(location, tuple | list) and location:
        return str(location[-1])
    return "body"


@router.get("/geo/countries", response_model=CountryListOut)
def get_countries(session: SessionDep) -> CountryListOut:
    rows = repository.fetch_countries(session)
    return CountryListOut(items=[CountryOut(id=row.id, name=row.name) for row in rows])


@router.get("/geo/cities", response_model=CityListOut)
def get_cities(request: Request, session: SessionDep) -> CityListOut:
    query = _validated(_CountryIdQuery, dict(request.query_params))
    rows = repository.fetch_cities(session, query.country_id)
    return CityListOut(
        items=[
            CityOut(id=row.id, name=row.name, timezone=row.timezone) for row in rows
        ]
    )


@router.get("/geo/places", response_model=PlaceListOut)
def get_places(request: Request, session: SessionDep) -> PlaceListOut:
    query = _validated(_CityIdQuery, dict(request.query_params))
    rows = repository.fetch_places(session, query.city_id)
    return PlaceListOut(items=[CountryOut(id=row.id, name=row.name) for row in rows])


@router.get("/agencies", response_model=AgencyListOut)
def get_agencies(session: SessionDep) -> AgencyListOut:
    rows = repository.fetch_agencies(session)
    return AgencyListOut(items=[AgencyOut(id=row.id, name=row.name) for row in rows])


@router.get("/excursions", response_model=ExcursionPageOut)
def get_excursions(
    request: Request, session: SessionDep, now: NowDep
) -> ExcursionPageOut:
    query = _validated(SearchQuery, dict(request.query_params))
    rows, total = repository.fetch_excursions(session, query, now)

    items = [
        ExcursionItemOut(
            id=row.id,
            title=row.title,
            agency=AgencyRefOut(id=row.agency_id, name=row.agency_name),
            price_rub=row.price_rub,
            duration_hours=row.duration_hours,
            rating=RatingOut(
                value=float(row.rating_value) if row.rating_value is not None else None,
                reviews_count=row.reviews_count,
            ),
            nearest_date=NearestDateOut(
                starts_at=format_starts_at(row.nearest_starts_at, row.timezone),
                timezone=row.timezone,
            ),
            photo_url=row.photo_url,
        )
        for row in rows
    ]

    return ExcursionPageOut(
        query=QueryEchoOut(
            place_id=query.place_id,
            date=query.date.isoformat() if query.date is not None else None,
            agency_id=query.agency_id,
            price_from=query.price_from,
            price_to=query.price_to,
            sort=query.sort,
            page=query.page,
        ),
        total=total,
        page=query.page,
        per_page=PER_PAGE,
        items=items,
    )
