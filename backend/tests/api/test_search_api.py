"""TC-01…TC-31, TC-34…TC-37 (ФТ-2…ФТ-11): `GET /api/v1/excursions`."""

from fastapi.testclient import TestClient

from tests.helpers import assert_validation_error, item_ids

PRICE_MESSAGE = "Укажите целое число больше 0"


def test_place_filter_tc01(
    client: TestClient, geo: dict[str, int], dataset_a: dict[str, int]
) -> None:
    response = client.get(f"/api/v1/excursions?place_id={geo['place1']}")

    assert response.status_code == 200
    payload = response.json()
    assert payload["total"] == 1
    assert item_ids(response) == [dataset_a["A1"]]


def test_draft_past_and_other_place_excluded_tc02(
    client: TestClient, geo: dict[str, int], dataset_d: dict[str, int]
) -> None:
    response = client.get(f"/api/v1/excursions?place_id={geo['place1']}")

    assert response.status_code == 200
    payload = response.json()
    assert payload["total"] == 4
    assert item_ids(response) == [
        dataset_d["D1"],
        dataset_d["D2"],
        dataset_d["D4"],
        dataset_d["D5"],
    ]


def test_calendar_date_by_city_timezone_tc04(
    client: TestClient, geo: dict[str, int], dataset_d: dict[str, int]
) -> None:
    response = client.get(f"/api/v1/excursions?place_id={geo['place1']}&date=2026-12-05")

    assert response.status_code == 200
    assert item_ids(response) == [dataset_d["D1"]]


def test_calendar_date_next_day_tc05(
    client: TestClient, geo: dict[str, int], dataset_d: dict[str, int]
) -> None:
    response = client.get(f"/api/v1/excursions?place_id={geo['place1']}&date=2026-12-06")

    assert response.status_code == 200
    assert item_ids(response) == [dataset_d["D2"]]


def test_calendar_date_without_matches_tc06(
    client: TestClient, geo: dict[str, int], dataset_d: dict[str, int]
) -> None:
    response = client.get(f"/api/v1/excursions?place_id={geo['place1']}&date=2026-12-04")

    assert response.status_code == 200
    payload = response.json()
    assert payload["items"] == []
    assert payload["total"] == 0


def test_past_local_time_excluded_tc07(
    client: TestClient, geo: dict[str, int], dataset_d: dict[str, int]
) -> None:
    response = client.get(f"/api/v1/excursions?place_id={geo['place1']}&date=2026-11-27")

    assert response.status_code == 200
    assert item_ids(response) == [dataset_d["D4"]]


def test_filters_are_combined_with_and_tc09(
    client: TestClient, geo: dict[str, int], dataset_a: dict[str, int]
) -> None:
    response = client.get(
        f"/api/v1/excursions?place_id={geo['place2']}&agency_id={geo['agency2']}"
        "&price_from=1800&price_to=2000&date=2026-12-06"
    )

    assert response.status_code == 200
    assert item_ids(response) == [dataset_a["A2"]]


def test_agency_filter_without_matches_tc10(
    client: TestClient, geo: dict[str, int], dataset_a: dict[str, int]
) -> None:
    response = client.get(f"/api/v1/excursions?place_id={geo['place2']}&agency_id={geo['agency1']}")

    assert response.status_code == 200
    assert item_ids(response) == []


def test_price_bounds_are_inclusive_tc11(
    client: TestClient, geo: dict[str, int], dataset_a: dict[str, int]
) -> None:
    response = client.get(
        f"/api/v1/excursions?place_id={geo['place1']}&price_from=1500&price_to=1500"
    )

    assert response.status_code == 200
    assert item_ids(response) == [dataset_a["A1"]]


def test_price_not_integer_tc12(client: TestClient, geo: dict[str, int]) -> None:
    response = client.get(f"/api/v1/excursions?place_id={geo['place1']}&price_from=abc")

    assert_validation_error(response, "price_from", PRICE_MESSAGE)


def test_price_negative_tc13(client: TestClient, geo: dict[str, int]) -> None:
    response = client.get(f"/api/v1/excursions?place_id={geo['place1']}&price_from=-100")

    assert_validation_error(response, "price_from", PRICE_MESSAGE)


def test_price_fraction_tc14(client: TestClient, geo: dict[str, int]) -> None:
    response = client.get(f"/api/v1/excursions?place_id={geo['place1']}&price_from=1500.5")

    assert_validation_error(response, "price_from", PRICE_MESSAGE)


def test_price_from_greater_than_to_tc15(client: TestClient, geo: dict[str, int]) -> None:
    response = client.get(
        f"/api/v1/excursions?place_id={geo['place1']}&price_from=2000&price_to=1500"
    )

    assert_validation_error(response, "price_to", "От не может быть больше До")


def test_price_zero_tc16(client: TestClient, geo: dict[str, int]) -> None:
    response = client.get(f"/api/v1/excursions?place_id={geo['place1']}&price_from=0")

    assert_validation_error(response, "price_from", PRICE_MESSAGE)


def test_list_item_fields_tc17(
    client: TestClient, geo: dict[str, int], dataset_a: dict[str, int]
) -> None:
    response = client.get(f"/api/v1/excursions?place_id={geo['place1']}")

    assert response.status_code == 200
    item = response.json()["items"][0]
    assert item["id"] == dataset_a["A1"]
    assert item["title"] == "Прогулка вокруг Шарташа"
    assert item["agency"] == {"id": geo["agency1"], "name": "Уральские маршруты"}
    assert item["price_rub"] == 1500
    assert isinstance(item["price_rub"], int)
    assert item["duration_hours"] == 2
    assert isinstance(item["duration_hours"], int)
    assert item["rating"] == {"value": 4.5, "reviews_count": 24}
    assert item["nearest_date"] == {
        "starts_at": "2026-12-05T10:00:00+05:00",
        "timezone": "Asia/Yekaterinburg",
    }
    assert item["photo_url"].startswith("https://storage.example/")


def test_no_reviews_rating_is_null_tc18(
    client: TestClient, geo: dict[str, int], dataset_a: dict[str, int]
) -> None:
    response = client.get(f"/api/v1/excursions?place_id={geo['place3']}")

    assert response.status_code == 200
    item = response.json()["items"][0]
    assert item["rating"] == {"value": None, "reviews_count": 0}


def test_sort_by_price_tc19(
    client: TestClient, geo: dict[str, int], dataset_v: dict[str, int]
) -> None:
    response = client.get(f"/api/v1/excursions?place_id={geo['place1']}&sort=price")

    assert response.status_code == 200
    assert item_ids(response) == [
        dataset_v["S1"],
        dataset_v["S4"],
        dataset_v["S2"],
        dataset_v["S5"],
        dataset_v["S3"],
    ]


def test_sort_by_nearest_date_tc20(
    client: TestClient, geo: dict[str, int], dataset_v: dict[str, int]
) -> None:
    response = client.get(f"/api/v1/excursions?place_id={geo['place1']}&sort=nearest_date")

    assert response.status_code == 200
    assert item_ids(response) == [
        dataset_v["S1"],
        dataset_v["S2"],
        dataset_v["S5"],
        dataset_v["S3"],
        dataset_v["S4"],
    ]


def test_sort_by_rating_tc21(
    client: TestClient, geo: dict[str, int], dataset_v: dict[str, int]
) -> None:
    response = client.get(f"/api/v1/excursions?place_id={geo['place1']}&sort=rating")

    assert response.status_code == 200
    assert item_ids(response) == [
        dataset_v["S1"],
        dataset_v["S2"],
        dataset_v["S5"],
        dataset_v["S4"],
        dataset_v["S3"],
    ]


def test_default_sort_is_price_tc22(
    client: TestClient, geo: dict[str, int], dataset_v: dict[str, int]
) -> None:
    response = client.get(f"/api/v1/excursions?place_id={geo['place1']}")

    assert response.status_code == 200
    assert item_ids(response) == [
        dataset_v["S1"],
        dataset_v["S4"],
        dataset_v["S2"],
        dataset_v["S5"],
        dataset_v["S3"],
    ]


def test_pagination_first_page_tc24(
    client: TestClient, geo: dict[str, int], dataset_p: dict[str, int]
) -> None:
    response = client.get(f"/api/v1/excursions?place_id={geo['place1']}&page=1&sort=price")

    assert response.status_code == 200
    payload = response.json()
    assert payload["per_page"] == 20
    assert payload["total"] == 21
    assert len(payload["items"]) == 20
    assert [item["price_rub"] for item in payload["items"]] == list(range(1001, 1021))


def test_pagination_second_page_tc25(
    client: TestClient, geo: dict[str, int], dataset_p: dict[str, int]
) -> None:
    response = client.get(f"/api/v1/excursions?place_id={geo['place1']}&page=2&sort=price")

    assert response.status_code == 200
    payload = response.json()
    assert payload["total"] == 21
    assert len(payload["items"]) == 1
    assert payload["items"][0]["price_rub"] == 1021


def test_page_after_last_tc26(
    client: TestClient, geo: dict[str, int], dataset_p: dict[str, int]
) -> None:
    response = client.get(f"/api/v1/excursions?place_id={geo['place1']}&page=99")

    assert response.status_code == 200
    payload = response.json()
    assert payload["items"] == []
    assert payload["total"] == 21


def test_page_zero_tc27(client: TestClient, geo: dict[str, int]) -> None:
    response = client.get(f"/api/v1/excursions?place_id={geo['place1']}&page=0")

    assert_validation_error(response, "page", "Проверьте параметры")


def test_query_echo_tc28(
    client: TestClient, geo: dict[str, int], dataset_a: dict[str, int]
) -> None:
    response = client.get(
        f"/api/v1/excursions?place_id={geo['place1']}&date=2026-12-05"
        f"&agency_id={geo['agency1']}&price_from=1500&price_to=2000"
        "&sort=rating&page=2"
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["query"] == {
        "place_id": geo["place1"],
        "date": "2026-12-05",
        "agency_id": geo["agency1"],
        "price_from": 1500,
        "price_to": 2000,
        "sort": "rating",
        "page": 2,
    }
    assert payload["page"] == 2
    assert payload["per_page"] == 20


def test_query_echo_defaults_tc28(
    client: TestClient, geo: dict[str, int], dataset_a: dict[str, int]
) -> None:
    """TC-28: отсутствующие параметры в `query` — `null`, значения по умолчанию."""
    response = client.get(f"/api/v1/excursions?place_id={geo['place1']}")

    assert response.status_code == 200
    payload = response.json()
    assert payload["query"] == {
        "place_id": geo["place1"],
        "date": None,
        "agency_id": None,
        "price_from": None,
        "price_to": None,
        "sort": "price",
        "page": 1,
    }
    assert payload["page"] == 1
    assert payload["per_page"] == 20


def test_empty_result_tc29(
    client: TestClient, geo: dict[str, int], dataset_a: dict[str, int]
) -> None:
    response = client.get(f"/api/v1/excursions?place_id={geo['place3']}&date=2026-12-05")

    assert response.status_code == 200
    payload = response.json()
    assert payload["items"] == []
    assert payload["total"] == 0


def test_place_id_required_tc30(client: TestClient) -> None:
    response = client.get("/api/v1/excursions")

    assert_validation_error(response, "place_id", "Проверьте параметры")


def test_unknown_place_is_empty_tc31(client: TestClient) -> None:
    response = client.get("/api/v1/excursions?place_id=999")

    assert response.status_code == 200
    payload = response.json()
    assert payload["items"] == []
    assert payload["total"] == 0


def test_agency_filter_returns_matching_place_tc34(
    client: TestClient, geo: dict[str, int], dataset_a: dict[str, int]
) -> None:
    first = client.get(f"/api/v1/excursions?place_id={geo['place1']}&agency_id={geo['agency1']}")
    second = client.get(f"/api/v1/excursions?place_id={geo['place3']}&agency_id={geo['agency1']}")

    assert item_ids(first) == [dataset_a["A1"]]
    assert item_ids(second) == [dataset_a["A3"]]


def test_invalid_date_tc35(client: TestClient, geo: dict[str, int]) -> None:
    response = client.get(f"/api/v1/excursions?place_id={geo['place1']}&date=2026-13-01")

    assert_validation_error(response, "date", "Проверьте параметры")


def test_invalid_sort_tc36(client: TestClient, geo: dict[str, int]) -> None:
    response = client.get(f"/api/v1/excursions?place_id={geo['place1']}&sort=cheap")

    assert_validation_error(response, "sort", "Проверьте параметры")


def test_invalid_agency_id_tc37(client: TestClient, geo: dict[str, int]) -> None:
    response = client.get(f"/api/v1/excursions?place_id={geo['place1']}&agency_id=-1")

    assert_validation_error(response, "agency_id", "Проверьте параметры")
