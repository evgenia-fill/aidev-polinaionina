"""API-тесты карточки экскурсии `GET /excursions/{id}`.

Источники ожиданий: `docs/api.md` §3, `docs/testing.md` §2, `docs/design.md` 2.5.
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient


@pytest.fixture()
def card_a1(client: TestClient, dataset_a: dict[str, int]) -> dict[str, object]:
    """Карточка экскурсии A1."""
    response = client.get(f"/api/v1/excursions/{dataset_a['A1']}")
    assert response.status_code == 200
    return response.json()


def test_card_returns_all_fields_tc12(card_a1: dict[str, object]) -> None:
    data = card_a1
    assert data["title"] == "Прогулка вокруг Шарташа"
    assert data["status"] == "published"
    assert data["agency"]["name"] == "Уральские маршруты"
    assert data["price_rub"] == 1500
    assert data["duration_hours"] == 2
    assert data["has_meal"] is False
    assert "description" in data
    assert "places" in data
    assert "dates" in data
    assert "photos" in data
    assert "rating" in data
    assert "reviews" in data


def test_card_places_order_tc12(card_a1: dict[str, object]) -> None:
    places = card_a1["places"]
    assert len(places) == 1
    assert places[0]["name"] == "Озеро Шарташ"
    assert places[0]["position"] == 1


def test_card_contacts_only_present_tc16(card_a1: dict[str, object]) -> None:
    contacts = card_a1["agency"]["contacts"]
    assert "phone" in contacts
    assert contacts["phone"] == "+7 (900) 000-11-22"
    assert "email" not in contacts
    assert "website" not in contacts


def test_card_rating_with_reviews_tc15(card_a1: dict[str, object]) -> None:
    rating = card_a1["rating"]
    assert rating["value"] == 4.5
    assert rating["reviews_count"] == 24


def test_card_reviews_demo_flag_tc32(card_a1: dict[str, object]) -> None:
    reviews = card_a1["reviews"]
    assert reviews["demo"] is True
    assert len(reviews["items"]) == 24


def test_card_no_reviews_rating_null_tc15(client: TestClient, dataset_a: dict[str, int]) -> None:
    response = client.get(f"/api/v1/excursions/{dataset_a['A3']}")
    assert response.status_code == 200
    data = response.json()
    assert data["rating"]["value"] is None
    assert data["rating"]["reviews_count"] == 0


def test_card_draft_returns_404_tc31(client: TestClient, dataset_a: dict[str, int]) -> None:
    response = client.get(f"/api/v1/excursions/{dataset_a['A5']}")
    assert response.status_code == 404
    error = response.json()["error"]
    assert error["code"] == "excursion_unavailable"
    assert error["message"] == "Экскурсия недоступна"


def test_card_unknown_returns_404_tc31(client: TestClient) -> None:
    response = client.get("/api/v1/excursions/999999")
    assert response.status_code == 404
    error = response.json()["error"]
    assert error["code"] == "excursion_unavailable"
    assert error["message"] == "Экскурсия недоступна"
