"""НФТ-3: 100 % админских маршрутов отдают 401 без сессии.

Маршруты берутся из OpenAPI, а не из списка руками, — новый админский
эндпоинт автоматически попадает под проверку (`docs/architecture.md` §5, §12.5).
"""

from datetime import UTC, datetime

import pytest
from app.core.clock import get_now
from app.db.session import get_session
from app.main import create_app
from fastapi.testclient import TestClient

FIXED_NOW = datetime(2026, 11, 27, 5, 0, tzinfo=UTC)

_ID_PLACEHOLDERS = {
    "{excursion_id}": "1",
    "{agency_id}": "1",
    "{country_id}": "1",
    "{city_id}": "1",
    "{place_id}": "1",
}


def _client(db_session) -> TestClient:
    app = create_app()
    app.dependency_overrides[get_session] = lambda: db_session
    app.dependency_overrides[get_now] = lambda: FIXED_NOW
    return TestClient(app)


def _admin_routes() -> list[tuple[str, str]]:
    app = create_app()
    routes: list[tuple[str, str]] = []
    for path, methods in app.openapi()["paths"].items():
        if not path.startswith("/api/v1/admin/"):
            continue
        for method in methods:
            # POST /admin/session — вход, сессия не нужна.
            if method.upper() == "POST" and path == "/api/v1/admin/session":
                continue
            routes.append((method.upper(), path))
    return routes


def _concrete(path: str) -> str:
    for placeholder, value in _ID_PLACEHOLDERS.items():
        path = path.replace(placeholder, value)
    return path


@pytest.mark.parametrize("method, path", _admin_routes())
def test_admin_route_requires_session(method: str, path: str, db_session) -> None:
    client = _client(db_session)
    resp = client.request(method, _concrete(path), json={})
    assert resp.status_code == 401, f"{method} {path} -> {resp.status_code}"
    assert resp.json()["error"]["code"] == "unauthorized"
