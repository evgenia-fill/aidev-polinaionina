"""Рейтинг экскурсии: медиана оценок (БП-4, ФТ-7)."""

from collections.abc import Sequence


def median_score(scores: Sequence[int]) -> float | None:
    """Медиана целых оценок 1–5 с одним знаком; без оценок — `None`."""
    if not scores:
        return None

    ordered = sorted(scores)
    middle = len(ordered) // 2
    if len(ordered) % 2 == 1:
        value = float(ordered[middle])
    else:
        value = (ordered[middle - 1] + ordered[middle]) / 2
    return round(value, 1)
