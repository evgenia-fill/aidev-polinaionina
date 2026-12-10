"""SQL админ-каталога: агентства и справочник «страна — город — место».

Здесь и только здесь собираются запросы. Роутер и домен SQL не знают.
Удаления нет: `spec.md` §6 (О-11) — только создание и правка.
"""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import Agency, City, Country, Place

# --- Агентства --------------------------------------------------------------


def list_agencies(session: Session) -> list[Agency]:
    return list(
        session.scalars(select(Agency).order_by(Agency.name, Agency.id)).all()
    )


def get_agency(session: Session, agency_id: int) -> Agency | None:
    return session.get(Agency, agency_id)


def create_agency(
    session: Session,
    *,
    name: str,
    phone: str | None,
    email: str | None,
    website: str | None,
) -> Agency:
    agency = Agency(name=name, phone=phone, email=email, website=website)
    session.add(agency)
    session.flush()
    return agency


def update_agency(session: Session, agency: Agency, **fields: object) -> Agency:
    for key, value in fields.items():
        setattr(agency, key, value)
    session.flush()
    return agency


# --- Страны -----------------------------------------------------------------


def list_countries(session: Session) -> list[Country]:
    return list(
        session.scalars(select(Country).order_by(Country.name, Country.id)).all()
    )


def get_country(session: Session, country_id: int) -> Country | None:
    return session.get(Country, country_id)


def create_country(session: Session, *, name: str) -> Country:
    country = Country(name=name)
    session.add(country)
    session.flush()
    return country


def update_country(session: Session, country: Country, *, name: str) -> Country:
    country.name = name
    session.flush()
    return country


# --- Города -----------------------------------------------------------------


def list_cities(session: Session, country_id: int | None = None) -> list[City]:
    statement = select(City).order_by(City.name, City.id)
    if country_id is not None:
        statement = statement.where(City.country_id == country_id)
    return list(session.scalars(statement).all())


def get_city(session: Session, city_id: int) -> City | None:
    return session.get(City, city_id)


def create_city(
    session: Session, *, country_id: int, name: str, timezone: str
) -> City:
    city = City(country_id=country_id, name=name, timezone=timezone)
    session.add(city)
    session.flush()
    return city


def update_city(session: Session, city: City, **fields: object) -> City:
    for key, value in fields.items():
        setattr(city, key, value)
    session.flush()
    return city


# --- Места ------------------------------------------------------------------


def list_places(session: Session, city_id: int | None = None) -> list[Place]:
    statement = select(Place).order_by(Place.name, Place.id)
    if city_id is not None:
        statement = statement.where(Place.city_id == city_id)
    return list(session.scalars(statement).all())


def get_place(session: Session, place_id: int) -> Place | None:
    return session.get(Place, place_id)


def create_place(session: Session, *, city_id: int, name: str) -> Place:
    place = Place(city_id=city_id, name=name)
    session.add(place)
    session.flush()
    return place


def update_place(session: Session, place: Place, **fields: object) -> Place:
    for key, value in fields.items():
        setattr(place, key, value)
    session.flush()
    return place
