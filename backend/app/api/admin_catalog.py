"""Роутер администратора: агентства и справочник (`api.md` §8).

Все маршруты защищены `require_admin` (НФТ-3). Роутер только принимает JSON,
вызывает домен и репозиторий, отдаёт Pydantic-модели.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Annotated, TypeVar

from fastapi import APIRouter, Depends, Query, status
from pydantic import BaseModel
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.dependencies import AdminDep, require_admin
from app.core.errors import (
    GENERIC_MESSAGE,
    DomainValidationError,
    FieldError,
    NotFoundError,
)
from app.db.models import AdminUser, Agency
from app.db.repositories import admin_catalog as repository
from app.db.repositories import audit as audit_repository
from app.db.session import get_session
from app.domain.admin_catalog import clean_contacts, clean_name, clean_timezone

T = TypeVar("T")

router = APIRouter(prefix="/admin", dependencies=[Depends(require_admin)])

SessionDep = Annotated[Session, Depends(get_session)]


def _audit(
    session: Session, admin: AdminUser, action: str, entity_type: str, entity_id: int
) -> None:
    """Записать действие администратора в журнал (ФТ-30)."""
    audit_repository.record_admin_action(
        session,
        admin_user_id=admin.id,
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
    )


# --- Модели запроса и ответа ------------------------------------------------


class AgencyIn(BaseModel):
    name: str
    phone: str | None = None
    email: str | None = None
    website: str | None = None


class AgencyPatch(BaseModel):
    name: str | None = None
    phone: str | None = None
    email: str | None = None
    website: str | None = None


class AgencyOut(BaseModel):
    id: int
    name: str
    phone: str | None
    email: str | None
    website: str | None


class AgencyListOut(BaseModel):
    items: list[AgencyOut]


class CountryIn(BaseModel):
    name: str


class CountryPatch(BaseModel):
    name: str | None = None


class CountryOut(BaseModel):
    id: int
    name: str


class CountryListOut(BaseModel):
    items: list[CountryOut]


class CityIn(BaseModel):
    country_id: int
    name: str
    timezone: str


class CityPatch(BaseModel):
    country_id: int | None = None
    name: str | None = None
    timezone: str | None = None


class CityOut(BaseModel):
    id: int
    country_id: int
    name: str
    timezone: str


class CityListOut(BaseModel):
    items: list[CityOut]


class PlaceIn(BaseModel):
    city_id: int
    name: str


class PlacePatch(BaseModel):
    city_id: int | None = None
    name: str | None = None


class PlaceOut(BaseModel):
    id: int
    city_id: int
    name: str


class PlaceListOut(BaseModel):
    items: list[PlaceOut]


# --- Агентства --------------------------------------------------------------


def _agency_out(agency: Agency) -> AgencyOut:
    return AgencyOut(
        id=agency.id,
        name=agency.name,
        phone=agency.phone,
        email=agency.email,
        website=agency.website,
    )


@router.get("/agencies", response_model=AgencyListOut)
def list_agencies(session: SessionDep) -> AgencyListOut:
    rows = repository.list_agencies(session)
    return AgencyListOut(items=[_agency_out(row) for row in rows])


@router.post("/agencies", response_model=AgencyOut, status_code=status.HTTP_201_CREATED)
def create_agency(body: AgencyIn, session: SessionDep, admin: AdminDep) -> AgencyOut:
    name = clean_name(body.name)
    phone, email, website = clean_contacts(body.phone, body.email, body.website)
    agency = repository.create_agency(
        session, name=name, phone=phone, email=email, website=website
    )
    _audit(session, admin, "create", "agency", agency.id)
    return _agency_out(agency)


@router.patch("/agencies/{agency_id}", response_model=AgencyOut)
def patch_agency(
    agency_id: int, body: AgencyPatch, session: SessionDep, admin: AdminDep
) -> AgencyOut:
    agency = repository.get_agency(session, agency_id)
    if agency is None:
        raise NotFoundError()

    provided = body.model_dump(exclude_unset=True)
    merged = {
        "name": provided.get("name", agency.name),
        "phone": provided.get("phone", agency.phone),
        "email": provided.get("email", agency.email),
        "website": provided.get("website", agency.website),
    }
    name = clean_name(merged["name"])
    phone, email, website = clean_contacts(merged["phone"], merged["email"], merged["website"])
    repository.update_agency(
        session, agency, name=name, phone=phone, email=email, website=website
    )
    _audit(session, admin, "update", "agency", agency.id)
    return _agency_out(agency)


# --- Страны -----------------------------------------------------------------


@router.get("/countries", response_model=CountryListOut)
def list_countries(session: SessionDep) -> CountryListOut:
    return CountryListOut(
        items=[
            CountryOut(id=row.id, name=row.name) for row in repository.list_countries(session)
        ]
    )


@router.post("/countries", response_model=CountryOut, status_code=status.HTTP_201_CREATED)
def create_country(body: CountryIn, session: SessionDep, admin: AdminDep) -> CountryOut:
    name = clean_name(body.name)
    country = _create_or_conflict(lambda: repository.create_country(session, name=name))
    _audit(session, admin, "create", "country", country.id)
    return CountryOut(id=country.id, name=country.name)


@router.patch("/countries/{country_id}", response_model=CountryOut)
def patch_country(
    country_id: int, body: CountryPatch, session: SessionDep, admin: AdminDep
) -> CountryOut:
    country = repository.get_country(session, country_id)
    if country is None:
        raise NotFoundError()
    if "name" in body.model_fields_set:
        name = clean_name(body.name)
        _create_or_conflict(lambda: repository.update_country(session, country, name=name))
        _audit(session, admin, "update", "country", country.id)
    return CountryOut(id=country.id, name=country.name)


# --- Города -----------------------------------------------------------------


@router.get("/cities", response_model=CityListOut)
def list_cities(
    session: SessionDep,
    country_id: Annotated[int | None, Query()] = None,
) -> CityListOut:
    return CityListOut(
        items=[
            CityOut(id=row.id, country_id=row.country_id, name=row.name, timezone=row.timezone)
            for row in repository.list_cities(session, country_id)
        ]
    )


@router.post("/cities", response_model=CityOut, status_code=status.HTTP_201_CREATED)
def create_city(body: CityIn, session: SessionDep, admin: AdminDep) -> CityOut:
    name = clean_name(body.name)
    timezone = clean_timezone(body.timezone)
    city = _create_or_conflict(
        lambda: repository.create_city(
            session, country_id=body.country_id, name=name, timezone=timezone
        )
    )
    _audit(session, admin, "create", "city", city.id)
    return CityOut(id=city.id, country_id=city.country_id, name=city.name, timezone=city.timezone)


@router.patch("/cities/{city_id}", response_model=CityOut)
def patch_city(
    city_id: int, body: CityPatch, session: SessionDep, admin: AdminDep
) -> CityOut:
    city = repository.get_city(session, city_id)
    if city is None:
        raise NotFoundError()

    fields: dict[str, object] = {}
    if "name" in body.model_fields_set:
        fields["name"] = clean_name(body.name)
    if "timezone" in body.model_fields_set:
        fields["timezone"] = clean_timezone(body.timezone)
    if "country_id" in body.model_fields_set and body.country_id is not None:
        fields["country_id"] = body.country_id

    if fields:
        _create_or_conflict(lambda: repository.update_city(session, city, **fields))
        _audit(session, admin, "update", "city", city.id)
    return CityOut(id=city.id, country_id=city.country_id, name=city.name, timezone=city.timezone)


# --- Места ------------------------------------------------------------------


@router.get("/places", response_model=PlaceListOut)
def list_places(
    session: SessionDep,
    city_id: Annotated[int | None, Query()] = None,
) -> PlaceListOut:
    return PlaceListOut(
        items=[
            PlaceOut(id=row.id, city_id=row.city_id, name=row.name)
            for row in repository.list_places(session, city_id)
        ]
    )


@router.post("/places", response_model=PlaceOut, status_code=status.HTTP_201_CREATED)
def create_place(body: PlaceIn, session: SessionDep, admin: AdminDep) -> PlaceOut:
    name = clean_name(body.name)
    place = _create_or_conflict(
        lambda: repository.create_place(session, city_id=body.city_id, name=name)
    )
    _audit(session, admin, "create", "place", place.id)
    return PlaceOut(id=place.id, city_id=place.city_id, name=place.name)


@router.patch("/places/{place_id}", response_model=PlaceOut)
def patch_place(
    place_id: int, body: PlacePatch, session: SessionDep, admin: AdminDep
) -> PlaceOut:
    place = repository.get_place(session, place_id)
    if place is None:
        raise NotFoundError()

    fields: dict[str, object] = {}
    if "name" in body.model_fields_set:
        fields["name"] = clean_name(body.name)
    if "city_id" in body.model_fields_set and body.city_id is not None:
        fields["city_id"] = body.city_id

    if fields:
        _create_or_conflict(lambda: repository.update_place(session, place, **fields))
        _audit(session, admin, "update", "place", place.id)
    return PlaceOut(id=place.id, city_id=place.city_id, name=place.name)


def _create_or_conflict(action: Callable[[], T]) -> T:
    """Выполнить запись, превратив нарушение уникальности в 400."""
    try:
        return action()
    except IntegrityError as exc:
        raise DomainValidationError([FieldError("body", GENERIC_MESSAGE)]) from exc
