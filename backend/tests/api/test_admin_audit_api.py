"""API-тесты журнала действий администратора (T-009, ФТ-30).

Тесты написаны до реализации (красный коммит): первый прогон должен упасть
из-за отсутствия таблицы `admin_audit` и реального `/admin/audit`.

Ожидания — `docs/api.md` §9, ФТ-30.
"""

import base64
import re
from datetime import UTC, datetime
from io import BytesIO

from app.core.clock import get_now
from app.db.session import get_session
from app.main import create_app
from fastapi.testclient import TestClient

FIXED_NOW = datetime(2026, 11, 27, 5, 0, tzinfo=UTC)
EMAIL = "admin@excursions-demo.ru"
PASSWORD = "SecurePass123!"
SECTION = "Что включено и что оплачивается отдельно"

# 1×1 px PNG.
PHOTO_BYTES = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg=="
)


def _client(db_session) -> TestClient:
    app = create_app()
    app.dependency_overrides[get_session] = lambda: db_session
    app.dependency_overrides[get_now] = lambda: FIXED_NOW
    return TestClient(app)


def _session_cookie(response) -> str:
    match = re.search(r"tropa_session=([^;]+)", response.headers["set-cookie"])
    assert match
    return match.group(1)


def _admin_client(db_session, admin_user) -> TestClient:
    client = _client(db_session)
    login = client.post(
        "/api/v1/admin/session", json={"email": EMAIL, "password": PASSWORD}
    )
    assert login.status_code == 200
    client.headers["Cookie"] = f"tropa_session={_session_cookie(login)}"
    return client


def _published_excursion(client: TestClient, geo: dict[str, int]) -> int:
    created = client.post(
        "/api/v1/admin/excursions",
        json={
            "agency_id": geo["agency1"],
            "title": "Прогулка вокруг Шарташа",
            "description": f"Текст. {SECTION}: …",
            "price_rub": 1500,
            "duration_hours": 2,
            "has_meal": False,
            "place_ids": [geo["place1"]],
            "dates": ["2026-12-05T05:00:00Z"],
        },
    ).json()
    client.post(
        f"/api/v1/admin/excursions/{created['id']}/photos",
        data={"alt": "Озеро Шарташ"},
        files={"file": ("cover.png", BytesIO(PHOTO_BYTES), "image/png")},
    )
    client.post(f"/api/v1/admin/excursions/{created['id']}/publish")
    return int(created["id"])


def test_publish_writes_audit(admin_user, db_session, geo):
    """TC-AU01: публикация экскурсии пишет запись в admin_audit (ФТ-30)."""
    client = _admin_client(db_session, admin_user)
    excursion_id = _published_excursion(client, geo)

    resp = client.get("/api/v1/admin/audit")
    assert resp.status_code == 200
    items = resp.json()["items"]
    assert any(
        item["action"] == "publish"
        and item["entity_type"] == "excursion"
        and item["entity_id"] == excursion_id
        and item["admin_email"] == EMAIL
        for item in items
    )


def test_agency_create_writes_audit(admin_user, db_session):
    """TC-AU02: создание агентства пишет запись в журнал."""
    client = _admin_client(db_session, admin_user)
    created = client.post(
        "/api/v1/admin/agencies",
        json={"name": "Уральские маршруты", "phone": "+7 (900) 000-11-22"},
    ).json()

    resp = client.get("/api/v1/admin/audit")
    assert any(
        item["action"] == "create"
        and item["entity_type"] == "agency"
        and item["entity_id"] == created["id"]
        for item in resp.json()["items"]
    )


def test_audit_filter_by_entity_type(admin_user, db_session, geo):
    """TC-AU03: фильтр по entity_type сужает выдачу."""
    client = _admin_client(db_session, admin_user)
    _published_excursion(client, geo)

    resp = client.get("/api/v1/admin/audit?entity_type=excursion")
    assert resp.status_code == 200
    items = resp.json()["items"]
    assert items
    assert all(item["entity_type"] == "excursion" for item in items)


def test_audit_requires_session(db_session):
    """TC-AU04: журнал без сессии → 401 (НФТ-3)."""
    client = _client(db_session)
    assert client.get("/api/v1/admin/audit").status_code == 401


def test_audit_is_append_only(admin_user, db_session):
    """TC-AU05: у журнала нет API на изменение и удаление (ФТ-30)."""
    client = _admin_client(db_session, admin_user)
    assert client.delete("/api/v1/admin/audit").status_code in (404, 405)
    assert client.patch("/api/v1/admin/audit").status_code in (404, 405)
