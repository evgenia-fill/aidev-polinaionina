"""Правила домена без БД и HTTP.

TC-03 (ФТ-2): черновик исключается из выдачи.
TC-08 (ФТ-4): ближайшая дата — только будущая.
"""

from app.domain.search import format_starts_at, is_visible, nearest_future_date

from tests.conftest import FIXED_NOW, utc


def test_draft_is_excluded_tc03() -> None:
    """Набор А: A1 опубликована с будущей датой, A5 — черновик."""
    candidates = [
        ("A1", "published", [utc(2026, 12, 5, 5)]),
        ("A5", "draft", [utc(2026, 12, 5, 7)]),
    ]

    visible = [
        name
        for name, status, starts_at in candidates
        if is_visible(status, starts_at, FIXED_NOW)
    ]

    assert visible == ["A1"]


def test_visible_requires_future_date() -> None:
    assert not is_visible("published", [utc(2026, 11, 26, 5)], FIXED_NOW)
    assert is_visible("published", [utc(2026, 12, 20, 5)], FIXED_NOW)


def test_nearest_date_skips_past_tc08() -> None:
    starts_at = [utc(2026, 11, 26, 5), utc(2026, 12, 20, 5)]

    nearest = nearest_future_date(starts_at, FIXED_NOW)

    assert nearest == utc(2026, 12, 20, 5)
    assert nearest is not None
    assert format_starts_at(nearest, "Asia/Yekaterinburg") == "2026-12-20T10:00:00+05:00"


def test_nearest_date_is_none_without_future() -> None:
    assert nearest_future_date([utc(2026, 11, 26, 5)], FIXED_NOW) is None
