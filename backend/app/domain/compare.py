"""Доменные правила сравнения экскурсий."""

from __future__ import annotations

from app.core.errors import GENERIC_MESSAGE, DomainValidationError, FieldError


def validate_compare_ids(raw_ids: str) -> list[int]:
    """Разобрать и проверить список id для сравнения: 2–4 целых чисел (БП-5).

    Ошибки валидации — `400` с полем `ids` и текстом «Проверьте параметры».
    """
    if not raw_ids:
        raise DomainValidationError([FieldError("ids", GENERIC_MESSAGE)])

    parts = [part.strip() for part in raw_ids.split(",")]
    if not 2 <= len(parts) <= 4:
        raise DomainValidationError([FieldError("ids", GENERIC_MESSAGE)])

    parsed: list[int] = []
    for part in parts:
        if not part.isdigit():
            raise DomainValidationError([FieldError("ids", GENERIC_MESSAGE)])
        value = int(part)
        if value <= 0:
            raise DomainValidationError([FieldError("ids", GENERIC_MESSAGE)])
        parsed.append(value)

    if len(set(parsed)) != len(parsed):
        raise DomainValidationError([FieldError("ids", GENERIC_MESSAGE)])

    return parsed
