"""TC-23 (ФТ-8, БП-4): медиана оценок."""

from app.domain.rating import median_score


def test_median_tc23() -> None:
    assert median_score([4, 4, 4, 4, 4, 5, 5, 5, 5]) == 4.0
    assert median_score([4, 4, 5, 5]) == 4.5
    assert median_score([]) is None
