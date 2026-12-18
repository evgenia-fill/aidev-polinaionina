"""API-тесты админ-каталога (T-007): агентства и справочник (ФТ-23, ФТ-24).

Тесты написаны до реализации (красный коммит): первый прогон должен упасть
из-за отсутствия эндпоинтов `/admin/agencies`, `/admin/countries`,
`/admin/cities`, `/admin/places`, а не из-за ошибок фикстур.

Ожидания взяты из `docs/api.md` §8 и `docs/design.md` 2.4 (А-4, А-5).
"""

import re
from datetime import UTC, datetime

from app.core.clock import get_now
from app.db.session import get_session
from app.main import create_app
from fastapi.testclient import TestClient

FIXED_NOW = datetime(2026, 11, 27, 5, 0, tzinfo=UTC)
EMAIL = "admin@excursions-demo.ru"
PASSWORD = "SecurePass123!"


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
    """Клиент с действующей админ-сессией (cookie `tropa_session`)."""
    client = _client(db_session)
    login = client.post(
        "/api/v1/admin/session", json={"email": EMAIL, "password": PASSWORD}
    )
    assert login.status_code == 200
    client.headers["Cookie"] = f"tropa_session={_session_cookie(login)}"
    return client


# --- Агентства (ФТ-23) ------------------------------------------------------


def test_create_agency_with_contact(admin_user, db_session):
    """TC-C01: агентство с контактом создаётся (201)."""
    client = _admin_client(db_session, admin_user)
    resp = client.post(
        "/api/v1/admin/agencies",
        json={
            "name": "Уральские маршруты",
            "phone": "+7 (900) 000-11-22",
            "email": "info@ural-demo.ru",
            "website": "https://ural-demo.ru",
        },
    )

    assert resp.status_code == 201
    body = resp.json()
    assert body["id"] > 0
    assert body["name"] == "Уральские маршруты"
    assert body["phone"] == "+7 (900) 000-11-22"


def test_create_agency_without_contact(admin_user, db_session):
    """TC-C02: агентство без контакта → 400 «Укажите хотя бы один контакт» (ФТ-23)."""
    client = _admin_client(db_session, admin_user)
    resp = client.post("/api/v1/admin/agencies", json={"name": "Без контактов"})

    assert resp.status_code == 400
    error = resp.json()["error"]
    assert error["code"] == "validation_failed"
    assert any(f["message"] == "Укажите хотя бы один контакт" for f in error["fields"])


def test_create_agency_without_name(admin_user, db_session):
    """TC-C03: агентство без названия → 400."""
    client = _admin_client(db_session, admin_user)
    resp = client.post(
        "/api/v1/admin/agencies", json={"name": "", "phone": "+7 (900) 000-11-22"}
    )

    assert resp.status_code == 400
    assert resp.json()["error"]["code"] == "validation_failed"


def test_list_agencies_requires_session(db_session):
    """TC-C04: список агентств без сессии → 401 (НФТ-3)."""
    client = _client(db_session)
    resp = client.get("/api/v1/admin/agencies")

    assert resp.status_code == 401
    assert resp.json()["error"]["code"] == "unauthorized"


def test_create_agency_invalid_phone(admin_user, db_session):
    """TC-C05: телефон без цифр → 400."""
    client = _admin_client(db_session, admin_user)
    resp = client.post(
        "/api/v1/admin/agencies", json={"name": "Тест", "phone": "g g"}
    )

    assert resp.status_code == 400
    assert any(
        f["field"] == "phone" and f["message"] == "Неверный формат телефона"
        for f in resp.json()["error"]["fields"]
    )


def test_create_agency_invalid_email(admin_user, db_session):
    """TC-C06: email без @ → 400."""
    client = _admin_client(db_session, admin_user)
    resp = client.post(
        "/api/v1/admin/agencies", json={"name": "Тест", "email": "g g"}
    )

    assert resp.status_code == 400
    assert any(
        f["field"] == "email" and f["message"] == "Неверный формат email"
        for f in resp.json()["error"]["fields"]
    )


def test_create_agency_invalid_website(admin_user, db_session):
    """TC-C07: сайт без http(s) → 400."""
    client = _admin_client(db_session, admin_user)
    resp = client.post(
        "/api/v1/admin/agencies", json={"name": "Тест", "website": "g g"}
    )

    assert resp.status_code == 400
    assert any(
        f["field"] == "website" and f["message"] == "Неверный формат сайта"
        for f in resp.json()["error"]["fields"]
    )


def test_patch_agency_partial(admin_user, db_session):
    """TC-C08: PATCH частичными полями обновляет только переданное."""
    client = _admin_client(db_session, admin_user)
    created = client.post(
        "/api/v1/admin/agencies",
        json={"name": "Городские истории", "phone": "+7 (900) 000-33-44"},
    ).json()

    resp = client.patch(
        f"/api/v1/admin/agencies/{created['id']}",
        json={"email": "hello@city-demo.ru"},
    )

    assert resp.status_code == 200
    body = resp.json()
    assert body["email"] == "hello@city-demo.ru"
    assert body["phone"] == "+7 (900) 000-33-44"
    assert body["name"] == "Городские истории"


def test_patch_agency_removing_last_contact(admin_user, db_session):
    """TC-C06: PATCH, убирающий последний контакт, → 400 (ФТ-23)."""
    client = _admin_client(db_session, admin_user)
    created = client.post(
        "/api/v1/admin/agencies", json={"name": "Один контакт", "email": "a@b.ru"}
    ).json()

    resp = client.patch(
        f"/api/v1/admin/agencies/{created['id']}", json={"email": None}
    )

    assert resp.status_code == 400
    assert any(
        f["message"] == "Укажите хотя бы один контакт"
        for f in resp.json()["error"]["fields"]
    )


# --- Страны -----------------------------------------------------------------


def test_create_and_list_country(admin_user, db_session):
    """TC-C07: создание страны и её список."""
    client = _admin_client(db_session, admin_user)
    created = client.post("/api/v1/admin/countries", json={"name": "Россия"})

    assert created.status_code == 201
    assert created.json()["name"] == "Россия"

    listing = client.get("/api/v1/admin/countries")
    assert listing.status_code == 200
    assert [item["name"] for item in listing.json()["items"]] == ["Россия"]


def test_list_countries_requires_session(db_session):
    """TC-C08: список стран без сессии → 401."""
    client = _client(db_session)
    assert client.get("/api/v1/admin/countries").status_code == 401


# --- Города (ФТ-24) ---------------------------------------------------------


def test_create_city_with_timezone(admin_user, db_session):
    """TC-C09: город с часовым поясом создаётся."""
    client = _admin_client(db_session, admin_user)
    country = client.post("/api/v1/admin/countries", json={"name": "Россия"}).json()

    resp = client.post(
        "/api/v1/admin/cities",
        json={
            "country_id": country["id"],
            "name": "Екатеринбург",
            "timezone": "Asia/Yekaterinburg",
        },
    )

    assert resp.status_code == 201
    body = resp.json()
    assert body["name"] == "Екатеринбург"
    assert body["timezone"] == "Asia/Yekaterinburg"
    assert body["country_id"] == country["id"]


def test_create_city_without_timezone(admin_user, db_session):
    """TC-C10: город без часового пояса → 400 «Укажите часовой пояс города» (ФТ-24)."""
    client = _admin_client(db_session, admin_user)
    country = client.post("/api/v1/admin/countries", json={"name": "Россия"}).json()

    resp = client.post(
        "/api/v1/admin/cities",
        json={"country_id": country["id"], "name": "Екатеринбург", "timezone": ""},
    )

    assert resp.status_code == 400
    assert any(
        f["message"] == "Укажите часовой пояс города"
        for f in resp.json()["error"]["fields"]
    )


def test_create_city_with_unknown_timezone(admin_user, db_session):
    """TC-C11: неизвестный часовой пояс → 400 (ФТ-24)."""
    client = _admin_client(db_session, admin_user)
    country = client.post("/api/v1/admin/countries", json={"name": "Россия"}).json()

    resp = client.post(
        "/api/v1/admin/cities",
        json={
            "country_id": country["id"],
            "name": "Екатеринбург",
            "timezone": "Nowhere/Fake",
        },
    )

    assert resp.status_code == 400
    assert any(
        f["message"] == "Укажите часовой пояс города"
        for f in resp.json()["error"]["fields"]
    )


# --- Места ------------------------------------------------------------------


def test_create_place(admin_user, db_session):
    """TC-C12: место создаётся и привязывается к городу."""
    client = _admin_client(db_session, admin_user)
    country = client.post("/api/v1/admin/countries", json={"name": "Россия"}).json()
    city = client.post(
        "/api/v1/admin/cities",
        json={
            "country_id": country["id"],
            "name": "Екатеринбург",
            "timezone": "Asia/Yekaterinburg",
        },
    ).json()

    resp = client.post(
        "/api/v1/admin/places", json={"city_id": city["id"], "name": "Озеро Шарташ"}
    )

    assert resp.status_code == 201
    body = resp.json()
    assert body["name"] == "Озеро Шарташ"
    assert body["city_id"] == city["id"]


def test_patch_country(admin_user, db_session):
    """TC-C13: PATCH страны обновляет название."""
    client = _admin_client(db_session, admin_user)
    created = client.post("/api/v1/admin/countries", json={"name": "Росия"}).json()

    resp = client.patch(
        f"/api/v1/admin/countries/{created['id']}", json={"name": "Россия"}
    )

    assert resp.status_code == 200
    assert resp.json()["name"] == "Россия"
