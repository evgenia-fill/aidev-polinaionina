"""Помощники проверок ответов API."""

from httpx import Response


def item_ids(response: Response) -> list[int]:
    return [item["id"] for item in response.json()["items"]]


def assert_validation_error(response: Response, field: str, message: str) -> None:
    assert response.status_code == 400
    payload = response.json()
    assert payload["error"]["code"] == "validation_failed"
    assert payload["error"]["message"] == "Проверьте параметры"
    assert payload["error"]["fields"] == [{"field": field, "message": message}]
