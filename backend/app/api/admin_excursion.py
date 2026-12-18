"""Роутер администратора: экскурсии, даты, публикация, фото (`api.md` §7).

Все маршруты защищены `require_admin` (НФТ-3). Роутер только принимает JSON,
вызывает домен и репозиторий, отдаёт Pydantic-модели.
"""

from __future__ import annotations

from collections.abc import Sequence
from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Depends, File, Form, Response, UploadFile, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.api.dependencies import AdminDep, require_admin
from app.core.clock import get_now
from app.core.errors import (
    GENERIC_MESSAGE,
    DomainValidationError,
    FieldError,
    NotFoundError,
    PublicationBlockedError,
)
from app.core.storage import (
    PhotoValidationError,
    delete_excursion_photo,
    save_excursion_photo,
)
from app.db.models import AdminUser, Excursion
from app.db.repositories import admin_excursion as repository
from app.db.repositories import audit as audit_repository
from app.db.session import get_session
from app.domain.publication import publication_blockers, validate_excursion_fields

router = APIRouter(prefix="/admin", dependencies=[Depends(require_admin)])

SessionDep = Annotated[Session, Depends(get_session)]
NowDep = Annotated[datetime, Depends(get_now)]


def _audit(
    session: Session, admin: AdminUser, action: str, excursion_id: int
) -> None:
    """Записать действие администратора с экскурсией в журнал (ФТ-30)."""
    audit_repository.record_admin_action(
        session,
        admin_user_id=admin.id,
        action=action,
        entity_type="excursion",
        entity_id=excursion_id,
    )


# --- Модели -----------------------------------------------------------------


class ExcursionIn(BaseModel):
    agency_id: int
    title: str
    description: str
    price_rub: int
    duration_hours: int
    has_meal: bool
    place_ids: list[int] = []
    dates: list[datetime] = []


class ExcursionPatch(BaseModel):
    agency_id: int | None = None
    title: str | None = None
    description: str | None = None
    price_rub: int | None = None
    duration_hours: int | None = None
    has_meal: bool | None = None
    place_ids: list[int] | None = None
    dates: list[datetime] | None = None


class PhotoOut(BaseModel):
    id: int
    url: str
    alt: str | None = None


class ExcursionOut(BaseModel):
    id: int
    title: str
    status: str
    agency_id: int
    description: str
    price_rub: int
    duration_hours: int
    has_meal: bool
    place_ids: list[int]
    dates: list[str]
    photos: list[PhotoOut]


class AgencyRef(BaseModel):
    id: int
    name: str


class AdminExcursionItemOut(BaseModel):
    id: int
    title: str
    agency: AgencyRef
    status: str
    price_rub: int
    duration_hours: int
    nearest_date: str | None


class AdminExcursionListOut(BaseModel):
    items: list[AdminExcursionItemOut]


# --- Вспомогательные проверки -----------------------------------------------


def _normalize_dates(dates: Sequence[datetime]) -> list[datetime]:
    """Привести даты к UTC; наивные значения считаем UTC (ФТ-26)."""
    normalized: list[datetime] = []
    for value in dates:
        if value.tzinfo is None:
            normalized.append(value.replace(tzinfo=UTC))
        else:
            normalized.append(value.astimezone(UTC))
    return normalized


def _require_excursion(session: Session, excursion_id: int) -> Excursion:
    excursion = repository.get_excursion(session, excursion_id)
    if excursion is None:
        raise NotFoundError()
    return excursion


def _validate_places(session: Session, place_ids: Sequence[int]) -> None:
    """Проверить существование мест и инвариант «один город» (data-model §3.1)."""
    if not place_ids:
        return
    if not repository.place_ids_exist(session, place_ids):
        raise DomainValidationError([FieldError("place_ids", GENERIC_MESSAGE)])
    if len(repository.city_ids_for_places(session, place_ids)) > 1:
        raise DomainValidationError([FieldError("place_ids", GENERIC_MESSAGE)])


def _validate_agency(session: Session, agency_id: int) -> None:
    if repository.get_agency(session, agency_id) is None:
        raise DomainValidationError([FieldError("agency_id", GENERIC_MESSAGE)])


def _excursion_out(session: Session, excursion: Excursion) -> ExcursionOut:
    return ExcursionOut(
        id=excursion.id,
        title=excursion.title,
        status=excursion.status,
        agency_id=excursion.agency_id,
        description=excursion.description,
        price_rub=excursion.price_rub,
        duration_hours=excursion.duration_hours,
        has_meal=excursion.has_meal,
        place_ids=repository.place_ids_of(session, excursion.id),
        dates=[value.isoformat() for value in repository.dates_of(session, excursion.id)],
        photos=[
            PhotoOut(id=photo.id, url=photo.url, alt=photo.alt)
            for photo in repository.photos_of(session, excursion.id)
        ],
    )


# --- Список и создание ------------------------------------------------------


@router.get("/excursions", response_model=AdminExcursionListOut)
def list_excursions(session: SessionDep, now: NowDep) -> AdminExcursionListOut:
    rows = repository.list_excursions(session, now)
    return AdminExcursionListOut(
        items=[
            AdminExcursionItemOut(
                id=row.id,
                title=row.title,
                agency=AgencyRef(id=row.agency_id, name=row.agency_name),
                status=row.status,
                price_rub=row.price_rub,
                duration_hours=row.duration_hours,
                nearest_date=(
                    row.nearest_starts_at.isoformat()
                    if row.nearest_starts_at is not None
                    else None
                ),
            )
            for row in rows
        ]
    )


@router.get("/excursions/{excursion_id}", response_model=ExcursionOut)
def get_excursion_admin(excursion_id: int, session: SessionDep) -> ExcursionOut:
    """Детали экскурсии для формы администратора (дополнение к api.md §7)."""
    excursion = _require_excursion(session, excursion_id)
    return _excursion_out(session, excursion)


@router.post(
    "/excursions", response_model=ExcursionOut, status_code=status.HTTP_201_CREATED
)
def create_excursion(
    body: ExcursionIn, session: SessionDep, now: NowDep, admin: AdminDep
) -> ExcursionOut:
    validate_excursion_fields(
        title=body.title,
        description=body.description,
        price_rub=body.price_rub,
        duration_hours=body.duration_hours,
    )
    _validate_agency(session, body.agency_id)
    _validate_places(session, body.place_ids)

    excursion = repository.create_excursion(
        session,
        agency_id=body.agency_id,
        title=body.title.strip(),
        description=body.description,
        price_rub=body.price_rub,
        duration_hours=body.duration_hours,
        has_meal=body.has_meal,
        place_ids=body.place_ids,
        dates=_normalize_dates(body.dates),
        now=now,
    )
    _audit(session, admin, "create", excursion.id)
    return _excursion_out(session, excursion)


@router.patch("/excursions/{excursion_id}", response_model=ExcursionOut)
def patch_excursion(
    excursion_id: int,
    body: ExcursionPatch,
    session: SessionDep,
    now: NowDep,
    admin: AdminDep,
) -> ExcursionOut:
    excursion = _require_excursion(session, excursion_id)
    provided = body.model_dump(exclude_unset=True)

    merged_title = provided.get("title", excursion.title)
    merged_description = provided.get("description", excursion.description)
    merged_price = provided.get("price_rub", excursion.price_rub)
    merged_duration = provided.get("duration_hours", excursion.duration_hours)
    validate_excursion_fields(
        title=merged_title,
        description=merged_description,
        price_rub=merged_price,
        duration_hours=merged_duration,
    )

    if "agency_id" in provided:
        _validate_agency(session, provided["agency_id"])
    if "place_ids" in provided:
        _validate_places(session, provided["place_ids"])

    fields: dict[str, object] = {}
    if "agency_id" in provided:
        fields["agency_id"] = provided["agency_id"]
    if "title" in provided:
        fields["title"] = str(merged_title).strip()
    if "description" in provided:
        fields["description"] = provided["description"]
    if "price_rub" in provided:
        fields["price_rub"] = provided["price_rub"]
    if "duration_hours" in provided:
        fields["duration_hours"] = provided["duration_hours"]
    if "has_meal" in provided:
        fields["has_meal"] = provided["has_meal"]

    dates = (
        _normalize_dates(provided["dates"]) if "dates" in provided else None
    )
    repository.update_excursion(
        session,
        excursion,
        fields=fields,
        place_ids=provided.get("place_ids"),
        dates=dates,
        now=now,
    )
    _audit(session, admin, "update", excursion.id)
    return _excursion_out(session, excursion)


# --- Публикация и снятие ----------------------------------------------------


@router.post("/excursions/{excursion_id}/publish", response_model=ExcursionOut)
def publish_excursion(
    excursion_id: int, session: SessionDep, now: NowDep, admin: AdminDep
) -> ExcursionOut:
    excursion = _require_excursion(session, excursion_id)
    place_ids = repository.place_ids_of(session, excursion.id)
    agency = repository.get_agency(session, excursion.agency_id)
    has_contact = agency is not None and any(
        (agency.phone, agency.email, agency.website)
    )

    blockers = publication_blockers(
        title=excursion.title,
        description=excursion.description,
        price_rub=excursion.price_rub,
        duration_hours=excursion.duration_hours,
        place_ids=place_ids,
        photo_count=repository.photo_count(session, excursion.id),
        has_contact=has_contact,
    )
    if blockers:
        raise PublicationBlockedError(blockers)

    repository.set_status(session, excursion, "published", now)
    _audit(session, admin, "publish", excursion.id)
    return _excursion_out(session, excursion)


@router.post("/excursions/{excursion_id}/unpublish", response_model=ExcursionOut)
def unpublish_excursion(
    excursion_id: int, session: SessionDep, now: NowDep, admin: AdminDep
) -> ExcursionOut:
    excursion = _require_excursion(session, excursion_id)
    repository.set_status(session, excursion, "draft", now)
    _audit(session, admin, "unpublish", excursion.id)
    return _excursion_out(session, excursion)


# --- Фото -------------------------------------------------------------------


MAX_PHOTOS = 10


@router.post(
    "/excursions/{excursion_id}/photos",
    response_model=PhotoOut,
    status_code=status.HTTP_201_CREATED,
)
def add_photo(
    excursion_id: int,
    session: SessionDep,
    admin: AdminDep,
    file: Annotated[UploadFile, File()],
    alt: Annotated[str | None, Form()] = None,
) -> PhotoOut:
    excursion = _require_excursion(session, excursion_id)
    if repository.photo_count(session, excursion.id) >= MAX_PHOTOS:
        raise DomainValidationError(
            [FieldError("file", f"Можно загрузить не более {MAX_PHOTOS} фото")]
        )
    content = file.file.read()
    try:
        url = save_excursion_photo(excursion.id, content, file.content_type)
    except PhotoValidationError as exc:
        raise DomainValidationError([FieldError("file", str(exc))]) from exc
    photo = repository.add_photo(session, excursion.id, url=url, alt=alt)
    _audit(session, admin, "add_photo", excursion.id)
    return PhotoOut(id=photo.id, url=photo.url, alt=photo.alt)


@router.delete(
    "/excursions/{excursion_id}/photos/{photo_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_photo(
    excursion_id: int,
    photo_id: int,
    session: SessionDep,
    admin: AdminDep,
) -> Response:
    excursion = _require_excursion(session, excursion_id)
    photo = repository.get_photo(session, photo_id)
    if photo is None or photo.excursion_id != excursion.id:
        raise NotFoundError()
    delete_excursion_photo(photo.url)
    repository.delete_photo(session, photo)
    _audit(session, admin, "delete_photo", excursion.id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
