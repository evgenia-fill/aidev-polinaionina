"""API-тесты сравнения экскурсий `GET /excursions/compare`.

Источники ожиданий: `docs/api.md` §4, `docs/testing.md` §2, `docs/design.md` 2.5.
"""

from __future__ import annotations

from fastapi.testclient import TestClient


def _ids_param(*ids: int) -> str:
    return ",".join(str(excursion_id) for excursion_id in ids)


def test_compare_two_published_ok(client: TestClient, dataset_a: dict[str, int]) -> None:
    a1, a2 = dataset_a["A1"], dataset_a["A2"]
    response = client.get(f"/api/v1/excursions/compare?ids={_ids_param(a1, a2)}")
    assert response.status_code == 200
    data = response.json()
    assert len(data["items"]) == 2
    assert data["removed"] == []


def test_compare_draft_removed(client: TestClient, dataset_a: dict[str, int]) -> None:
    a1, a2, a5 = dataset_a["A1"], dataset_a["A2"], dataset_a["A5"]
    response = client.get(f"/api/v1/excursions/compare?ids={_ids_param(a1, a2, a5)}")
    assert response.status_code == 200
    data = response.json()
    assert len(data["items"]) == 2
    removed_ids = {item["id"] for item in data["removed"]}
    assert a5 in removed_ids
    assert data["removed"][0]["reason"] == "draft"
    assert "снята с публикации" in data["removed"][0]["message"]


def test_compare_item_fields(client: TestClient, dataset_a: dict[str, int]) -> None:
    a1, a2 = dataset_a["A1"], dataset_a["A2"]
    response = client.get(f"/api/v1/excursions/compare?ids={_ids_param(a1, a2)}")
    assert response.status_code == 200
    data = response.json()
    item_by_id = {item["id"]: item for item in data["items"]}
    item = item_by_id[a1]
    assert item["title"] == "Прогулка вокруг Шарташа"
    assert item["price_rub"] == 1500
    assert item["duration_hours"] == 2
    assert item["has_meal"] is False
    assert item["places"] == ["Озеро Шарташ"]
    assert item["rating"]["value"] == 4.5
    assert item["rating"]["reviews_count"] == 24
    assert "nearest_date" in item
    assert item["nearest_date"]["timezone"] == "Asia/Yekaterinburg"


def test_compare_too_few_ids(client: TestClient, dataset_a: dict[str, int]) -> None:
    response = client.get(f"/api/v1/excursions/compare?ids={_ids_param(dataset_a['A1'])}")
    assert response.status_code == 400


def test_compare_too_many_ids(client: TestClient, dataset_a: dict[str, int]) -> None:
    all_ids = [dataset_a[key] for key in ("A1", "A2", "A3", "A4", "A5")]
    response = client.get(f"/api/v1/excursions/compare?ids={_ids_param(*all_ids)}")
    assert response.status_code == 400


def test_compare_invalid_ids(client: TestClient) -> None:
    response = client.get("/api/v1/excursions/compare?ids=abc,1")
    assert response.status_code == 400


def test_compare_invalid_ids_error_format(client: TestClient) -> None:
    response = client.get("/api/v1/excursions/compare?ids=abc,1")
    assert response.status_code == 400
    error = response.json()["error"]
    assert error["code"] == "validation_failed"
    assert any(field["field"] == "ids" for field in error["fields"])


def test_compare_zero_id(client: TestClient) -> None:
    response = client.get("/api/v1/excursions/compare?ids=0,1")
    assert response.status_code == 400


def test_compare_duplicate_ids(client: TestClient) -> None:
    response = client.get("/api/v1/excursions/compare?ids=1,1,2")
    assert response.status_code == 400
