"""Unit-тесты правил сравнения экскурсий."""

from __future__ import annotations

import pytest
from app.core.errors import DomainValidationError
from app.domain.compare import validate_compare_ids


def test_valid_ids_parsed() -> None:
    assert validate_compare_ids("1,2,3") == [1, 2, 3]


def test_too_few_ids_rejected() -> None:
    with pytest.raises(DomainValidationError):
        validate_compare_ids("1")


def test_too_many_ids_rejected() -> None:
    with pytest.raises(DomainValidationError):
        validate_compare_ids("1,2,3,4,5")


def test_invalid_ids_rejected() -> None:
    with pytest.raises(DomainValidationError):
        validate_compare_ids("abc,1")


def test_empty_ids_rejected() -> None:
    with pytest.raises(DomainValidationError):
        validate_compare_ids("")


def test_zero_id_rejected() -> None:
    with pytest.raises(DomainValidationError):
        validate_compare_ids("0,1")


def test_duplicate_ids_rejected() -> None:
    with pytest.raises(DomainValidationError):
        validate_compare_ids("1,1,2")
