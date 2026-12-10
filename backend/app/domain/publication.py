"""Доменные правила экскурсии и публикации (ФТ-25…ФТ-28).

Модуль не знает SQL и HTTP: только проверки полей, раздела описания и
полноты набора для публикации. Ожидания — `docs/api.md` §7, БП-3, БП-9.
"""

from __future__ import annotations

from collections.abc import Sequence

from app.core.errors import (
    GENERIC_MESSAGE,
    DomainValidationError,
    FieldError,
)

PUBLICATION_SECTION = "Что включено и что оплачивается отдельно"
PRICE_MESSAGE = "Цена должна быть больше 0"
DURATION_MESSAGE = "Длительность должна быть больше 0"
TITLE_MESSAGE = "Заполните название"
SECTION_MESSAGE = f"Добавьте раздел „{PUBLICATION_SECTION}“"
PHOTO_MESSAGE = "Добавьте хотя бы одно фото"
CONTACT_MESSAGE = "Укажите хотя бы один контакт"


def has_section(description: str | None) -> bool:
    """Проверить наличие раздела «Что включено и что оплачивается отдельно»."""
    if not description:
        return False
    return PUBLICATION_SECTION in description


def validate_excursion_fields(
    *,
    title: str | None,
    description: str | None,
    price_rub: int | None,
    duration_hours: int | None,
) -> None:
    """Проверки, обязательные при сохранении экскурсии (ФТ-28, БП-3)."""
    fields = _field_blockers(
        title=title,
        description=description,
        price_rub=price_rub,
        duration_hours=duration_hours,
    )
    if fields:
        raise DomainValidationError(fields)


def publication_blockers(
    *,
    title: str | None,
    description: str | None,
    price_rub: int | None,
    duration_hours: int | None,
    place_ids: Sequence[int],
    photo_count: int,
    has_contact: bool,
) -> list[FieldError]:
    """Перечень незаполненного, блокирующего публикацию (ФТ-25, БП-3)."""
    fields = _field_blockers(
        title=title,
        description=description,
        price_rub=price_rub,
        duration_hours=duration_hours,
    )
    if not place_ids:
        fields.append(FieldError("places", GENERIC_MESSAGE))
    if photo_count < 1:
        fields.append(FieldError("photos", PHOTO_MESSAGE))
    if not has_contact:
        fields.append(FieldError("contacts", CONTACT_MESSAGE))
    return fields


def _field_blockers(
    *,
    title: str | None,
    description: str | None,
    price_rub: int | None,
    duration_hours: int | None,
) -> list[FieldError]:
    fields: list[FieldError] = []
    if not title or not title.strip():
        fields.append(FieldError("title", TITLE_MESSAGE))
    if price_rub is None or price_rub <= 0:
        fields.append(FieldError("price_rub", PRICE_MESSAGE))
    if duration_hours is None or duration_hours <= 0:
        fields.append(FieldError("duration_hours", DURATION_MESSAGE))
    if not has_section(description):
        fields.append(FieldError("description", SECTION_MESSAGE))
    return fields
