"""Доменные правила админ-каталога: агентства и справочник.

Модуль не знает SQL и HTTP: только валидация ФТ-23 и ФТ-24.
Ожидания — `docs/api.md` §8, `docs/design.md` 2.4 (А-4, А-5).
"""

from __future__ import annotations

import re
from urllib.parse import urlparse
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from app.core.errors import DomainValidationError, FieldError

AGENCY_CONTACT_MESSAGE = "Укажите хотя бы один контакт"
PHONE_MESSAGE = "Неверный формат телефона"
EMAIL_MESSAGE = "Неверный формат email"
WEBSITE_MESSAGE = "Неверный формат сайта"
CITY_TIMEZONE_MESSAGE = "Укажите часовой пояс города"
NAME_MESSAGE = "Заполните название"

_PHONE_RE = re.compile(r"^[\d\s()+.-]+$")
_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def clean_name(value: str | None, field: str = "name") -> str:
    """Проверить непустое название и вернуть его без крайних пробелов."""
    if value is None or not value.strip():
        raise DomainValidationError([FieldError(field, NAME_MESSAGE)])
    return value.strip()


def clean_contacts(
    phone: str | None, email: str | None, website: str | None
) -> tuple[str | None, str | None, str | None]:
    """ФТ-23, БП-9: хотя бы один контакт и корректный формат каждого.

    Пустые строки считаются отсутствием контакта.
    """
    phone = _blank_to_none(phone)
    email = _blank_to_none(email)
    website = _blank_to_none(website)

    errors: list[FieldError] = []
    if phone is not None and not _is_phone(phone):
        errors.append(FieldError("phone", PHONE_MESSAGE))
    if email is not None and not _is_email(email):
        errors.append(FieldError("email", EMAIL_MESSAGE))
    if website is not None and not _is_website(website):
        errors.append(FieldError("website", WEBSITE_MESSAGE))

    if phone is None and email is None and website is None:
        errors.append(FieldError("contacts", AGENCY_CONTACT_MESSAGE))

    if errors:
        raise DomainValidationError(errors)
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


def _is_phone(value: str) -> bool:
    """Телефон: только цифры, пробелы и разделители; минимум 7 цифр."""
    if not _PHONE_RE.match(value):
        return False
    digits = sum(ch.isdigit() for ch in value)
    return digits >= 7


def _is_email(value: str) -> bool:
    return bool(_EMAIL_RE.match(value))


def _is_website(value: str) -> bool:
    """Сайт: URL со схемой http/https и непустым хостом."""
    parsed = urlparse(value)
    return parsed.scheme in {"http", "https"} and bool(parsed.netloc)


def _blank_to_none(value: str | None) -> str | None:
    if value is None:
        return None
    stripped = value.strip()
    return stripped or None
