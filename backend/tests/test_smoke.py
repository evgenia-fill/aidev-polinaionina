"""Smoke-тесты каркаса T-000.

Проверяют, что приложение собирается и обработчик ошибок отдаёт формат
`docs/api.md` §0. Бизнес-логики фичи здесь нет — она проверяется в T-001.
"""

from app.core.errors import DomainValidationError, FieldError
from app.main import create_app
from fastapi.testclient import TestClient


def test_app_is_created() -> None:
    app = create_app()
    assert app.title == "Тропа API"


def test_error_handler_uses_api_format() -> None:
    app = create_app()

    @app.get("/boom")
    def boom() -> None:
        raise DomainValidationError(
            [FieldError("price_from", "Укажите целое число больше 0")]
        )

    client = TestClient(app)
    response = client.get("/boom")

    assert response.status_code == 400
    assert response.json() == {
        "error": {
            "code": "validation_failed",
            "message": "Проверьте параметры",
            "fields": [{"field": "price_from", "message": "Укажите целое число больше 0"}],
        }
    }
