"""Unit-тесты доменных правил карточки экскурсии."""

from datetime import UTC, datetime

from app.domain.excursion import is_excursion_available

NOW = datetime(2026, 11, 27, 5, 0, tzinfo=UTC)
FUTURE = datetime(2026, 12, 5, 5, 0, tzinfo=UTC)
PAST = datetime(2026, 11, 27, 4, 0, tzinfo=UTC)


def test_published_with_future_date_is_available() -> None:
    assert is_excursion_available("published", [FUTURE], NOW) is True


def test_draft_is_not_available() -> None:
    assert is_excursion_available("draft", [FUTURE], NOW) is False


def test_published_with_only_past_dates_is_not_available() -> None:
    assert is_excursion_available("published", [PAST], NOW) is False
