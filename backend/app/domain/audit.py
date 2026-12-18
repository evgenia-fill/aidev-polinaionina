"""Доменные правила журналов событий и действий (ФТ-30, ФТ-33).

Модуль не знает SQL и HTTP: только типы гостевых событий и их проверку.
"""

from __future__ import annotations

from app.core.errors import GENERIC_MESSAGE, DomainValidationError, FieldError

GUEST_EVENT_TYPES = ("card_open", "contact_click", "compare_open")


def validate_event_type(value: object) -> str:
    """Проверить тип гостевого события (ФТ-33)."""
    if isinstance(value, str) and value in GUEST_EVENT_TYPES:
        return value
    raise DomainValidationError([FieldError("type", GENERIC_MESSAGE)])
