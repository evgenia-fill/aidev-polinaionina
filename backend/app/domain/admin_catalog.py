"""Доменные правила админ-каталога: агентства и справочник.

Модуль не знает SQL и HTTP: только валидация ФТ-23 и ФТ-24.
Ожидания — `docs/api.md` §8, `docs/design.md` 2.4 (А-4, А-5).
"""

from __future__ import annotations

from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from app.core.errors import DomainValidationError, FieldError

AGENCY_CONTACT_MESSAGE = "Укажите хотя бы один контакт"
CITY_TIMEZONE_MESSAGE = "Укажите часовой пояс города"
NAME_MESSAGE = "Заполните название"


def clean_name(value: str | None, field: str = "name") -> str:
    """Проверить непустое название и вернуть его без крайних пробелов."""
    if value is None or not value.strip():
        raise DomainValidationError([FieldError(field, NAME_MESSAGE)])
    return value.strip()


def clean_contacts(
    phone: str | None, email: str | None, website: str | None
) -> tuple[str | None, str | None, str | None]:
    """ФТ-23, БП-9: хотя бы один контакт, пустые строки — это отсутствие."""
    phone = _blank_to_none(phone)
    email = _blank_to_none(email)
    website = _blank_to_none(website)
    if phone is None and email is None and website is None:
        raise DomainValidationError([FieldError("contacts", AGENCY_CONTACT_MESSAGE)])
    return phone, email, website


def clean_timezone(value: str | None) -> str:
    """ФТ-24: часовой пояс города обязателен и должен быть известен IANA."""
    if value is None or not value.strip():
        raise DomainValidationError([FieldError("timezone", CITY_TIMEZONE_MESSAGE)])
    name = value.strip()
    try:
        ZoneInfo(name)
    except (ZoneInfoNotFoundError, ValueError):
        raise DomainValidationError(
            [FieldError("timezone", CITY_TIMEZONE_MESSAGE)]
        ) from None
    return name


def _blank_to_none(value: str | None) -> str | None:
    if value is None:
        return None
    stripped = value.strip()
    return stripped or None
