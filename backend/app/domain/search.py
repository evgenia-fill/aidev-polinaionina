"""Домен поиска: параметры запроса и правила ФТ-2…ФТ-8.

Модуль не знает ни SQL, ни HTTP: только разбор параметров, доменные ошибки и
правила видимости/ближайшей даты. Ожидания — `docs/api.md` §2, `docs/testing.md`.
"""

from __future__ import annotations

import re
from collections.abc import Iterable, Sequence
from datetime import date as DateValue
from datetime import datetime
from zoneinfo import ZoneInfo

from pydantic import BaseModel, ConfigDict, field_validator, model_validator

from app.core.errors import GENERIC_MESSAGE, DomainValidationError, FieldError

PER_PAGE = 20
DEFAULT_SORT = "price"
SORT_VALUES = ("price", "rating", "nearest_date")

PRICE_MESSAGE = "Укажите целое число больше 0"
PRICE_ORDER_MESSAGE = "От не может быть больше До"

_DATE_PATTERN = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def parse_positive_int(value: object, field: str, message: str) -> int:
    """Разобрать целое > 0 из строки запроса или вернуть доменную ошибку."""
    if isinstance(value, bool) or value is None:
        raise DomainValidationError([FieldError(field, message)])

    if isinstance(value, int):
        number = value
    elif isinstance(value, str):
        text = value.strip()
        if not text.isdigit():
            raise DomainValidationError([FieldError(field, message)])
        number = int(text)
    else:
        raise DomainValidationError([FieldError(field, message)])

    if number <= 0:
        raise DomainValidationError([FieldError(field, message)])
    return number


class SearchQuery(BaseModel):
    """Нормализованные параметры `GET /excursions` (`api.md` §2)."""

    model_config = ConfigDict(frozen=True, extra="ignore")

    place_id: int
    date: DateValue | None = None
    agency_id: int | None = None
    price_from: int | None = None
    price_to: int | None = None
    sort: str = DEFAULT_SORT
    page: int = 1

    @field_validator("place_id", mode="before")
    @classmethod
    def _validate_place(cls, value: object) -> int:
        return parse_positive_int(value, "place_id", GENERIC_MESSAGE)

    @field_validator("agency_id", "page", mode="before")
    @classmethod
    def _validate_optional_int(cls, value: object, info: object) -> int | None:
        field = getattr(info, "field_name", "page")
        if value is None:
            return None
        return parse_positive_int(value, str(field), GENERIC_MESSAGE)

    @field_validator("price_from", "price_to", mode="before")
    @classmethod
    def _validate_price(cls, value: object, info: object) -> int | None:
        field = getattr(info, "field_name", "price_from")
        if value is None:
            return None
        return parse_positive_int(value, str(field), PRICE_MESSAGE)

    @field_validator("date", mode="before")
    @classmethod
    def _validate_date(cls, value: object) -> DateValue | None:
        if value is None:
            return None
        if isinstance(value, datetime):
            return value.date()
        if isinstance(value, DateValue):
            return value
        if isinstance(value, str) and _DATE_PATTERN.match(value.strip()):
            try:
                return DateValue.fromisoformat(value.strip())
            except ValueError as exc:
                raise DomainValidationError(
                    [FieldError("date", GENERIC_MESSAGE)]
                ) from exc
        raise DomainValidationError([FieldError("date", GENERIC_MESSAGE)])

    @field_validator("sort", mode="before")
    @classmethod
    def _validate_sort(cls, value: object) -> str:
        if isinstance(value, str) and value in SORT_VALUES:
            return value
        raise DomainValidationError([FieldError("sort", GENERIC_MESSAGE)])

    @model_validator(mode="after")
    def _validate_price_order(self) -> SearchQuery:
        if (
            self.price_from is not None
            and self.price_to is not None
            and self.price_from > self.price_to
        ):
            raise DomainValidationError([FieldError("price_to", PRICE_ORDER_MESSAGE)])
        return self


def is_visible(status: str, starts_at: Iterable[datetime], now: datetime) -> bool:
    """ФТ-2, ФТ-4: только опубликованные и хотя бы одна будущая дата."""
    return status == "published" and any(starts > now for starts in starts_at)


def nearest_future_date(
    starts_at: Sequence[datetime], now: datetime
) -> datetime | None:
    """ФТ-7: ближайшая будущая дата; прошедшие не учитываются."""
    future = [starts for starts in starts_at if starts > now]
    return min(future) if future else None


def format_starts_at(starts_at: datetime, timezone_name: str) -> str:
    """ISO-строка с поясом города (НФТ-5: без форматирования для человека)."""
    return starts_at.astimezone(ZoneInfo(timezone_name)).isoformat()
