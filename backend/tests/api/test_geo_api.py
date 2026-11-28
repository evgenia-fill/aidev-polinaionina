"""TC-32, TC-33 (ФТ-2): справочные чтения «страна → город → место» и агентства."""

from fastapi.testclient import TestClient

from tests.helpers import assert_validation_error


def test_countries_tc32(client: TestClient, geo: dict[str, int]) -> None:
    response = client.get("/api/v1/geo/countries")

    assert response.status_code == 200
    assert response.json() == {"items": [{"id": geo["country_id"], "name": "Россия"}]}


def test_cities_tc32(client: TestClient, geo: dict[str, int]) -> None:
    response = client.get(f"/api/v1/geo/cities?country_id={geo['country_id']}")

    assert response.status_code == 200
    assert response.json() == {
        "items": [
            {
                "id": geo["city_id"],
                "name": "Екатеринбург",
                "timezone": "Asia/Yekaterinburg",
            }
        ]
    }


def test_places_tc32(client: TestClient, geo: dict[str, int]) -> None:
    response = client.get(f"/api/v1/geo/places?city_id={geo['city_id']}")

    assert response.status_code == 200
    items = response.json()["items"]
    assert [item["name"] for item in items] == [
        "Граница Европы и Азии",
        "Исторический центр Екатеринбурга",
        "Озеро Шарташ",
    ]


def test_agencies_tc32(client: TestClient, geo: dict[str, int]) -> None:
    response = client.get("/api/v1/agencies")

    assert response.status_code == 200
    items = response.json()["items"]
    assert [item["name"] for item in items] == [
        "Городские истории",
        "Уральские маршруты",
    ]
    assert all(set(item) == {"id", "name"} for item in items)


def test_cities_requires_country_tc33(client: TestClient) -> None:
    response = client.get("/api/v1/geo/cities")

    assert_validation_error(response, "country_id", "Проверьте параметры")


def test_places_requires_city(client: TestClient) -> None:
    response = client.get("/api/v1/geo/places")

    assert_validation_error(response, "city_id", "Проверьте параметры")
