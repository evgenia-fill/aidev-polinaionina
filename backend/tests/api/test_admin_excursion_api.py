"""API-тесты админ-экскурсий (T-008): CRUD, публикация, даты, фото.

Тесты написаны до реализации (красный коммит): первый прогон должен упасть
из-за отсутствия эндпоинтов `/admin/excursions*`, а не из-за ошибок фикстур.

Ожидания — `docs/api.md` §7, `docs/design.md` 2.4 (А-3), `docs/spec.md` §4
(ФТ-25, ФТ-26, ФТ-27, ФТ-28).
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


def _excursion_body(geo: dict[str, int], **overrides: object) -> dict[str, object]:
    body: dict[str, object] = {
        "agency_id": geo["agency1"],
        "title": "Прогулка вокруг Шарташа",
        "description": f"Текст экскурсии. {SECTION}: входной билет не входит.",
        "price_rub": 1500,
        "duration_hours": 2,
        "has_meal": False,
        "place_ids": [geo["place1"]],
        "dates": ["2026-12-05T05:00:00Z"],
    }
    body.update(overrides)
    return body


def _create(client: TestClient, geo: dict[str, int], **overrides: object) -> dict:
    resp = client.post("/api/v1/admin/excursions", json=_excursion_body(geo, **overrides))
    assert resp.status_code == 201, resp.text
    return resp.json()


# 1×1 px PNG.
PHOTO_BYTES = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg=="
)


def _add_photo(client: TestClient, excursion_id: int) -> dict:
    """Добавить фото через multipart/form-data."""
    resp = client.post(
        f"/api/v1/admin/excursions/{excursion_id}/photos",
        data={"alt": "Озеро Шарташ"},
        files={"file": ("cover.png", BytesIO(PHOTO_BYTES), "image/png")},
    )
    assert resp.status_code == 201, resp.text
    return resp.json()


# --- Создание и валидация (ФТ-25, ФТ-28) ------------------------------------


def test_create_excursion_is_draft(admin_user, db_session, geo):
    """TC-E01: новая экскурсия создаётся черновиком (ФТ-25)."""
    client = _admin_client(db_session, admin_user)
    body = _create(client, geo)

    assert body["status"] == "draft"
    assert body["id"] > 0
    assert body["title"] == "Прогулка вокруг Шарташа"


def test_create_excursion_price_zero(admin_user, db_session, geo):
    """TC-E02: цена 0 → 400 «Цена должна быть больше 0» (ФТ-28)."""
    client = _admin_client(db_session, admin_user)
    resp = client.post(
        "/api/v1/admin/excursions", json=_excursion_body(geo, price_rub=0)
    )

    assert resp.status_code == 400
    assert any(
        f["message"] == "Цена должна быть больше 0"
        for f in resp.json()["error"]["fields"]
    )


def test_create_excursion_duration_zero(admin_user, db_session, geo):
    """TC-E03: длительность 0 → 400 «Длительность должна быть больше 0» (ФТ-28)."""
    client = _admin_client(db_session, admin_user)
    resp = client.post(
        "/api/v1/admin/excursions", json=_excursion_body(geo, duration_hours=0)
    )

    assert resp.status_code == 400
    assert any(
        f["message"] == "Длительность должна быть больше 0"
        for f in resp.json()["error"]["fields"]
    )


def test_create_excursion_empty_title(admin_user, db_session, geo):
    """TC-E04: пустое название → 400 «Заполните название»."""
    client = _admin_client(db_session, admin_user)
    resp = client.post("/api/v1/admin/excursions", json=_excursion_body(geo, title="  "))

    assert resp.status_code == 400
    assert any(
        f["message"] == "Заполните название" for f in resp.json()["error"]["fields"]
    )


def test_create_excursion_without_section(admin_user, db_session, geo):
    """TC-E05: описание без раздела «Что включено…» → 400 (БП-3)."""
    client = _admin_client(db_session, admin_user)
    resp = client.post(
        "/api/v1/admin/excursions",
        json=_excursion_body(geo, description="Просто описание без нужного раздела"),
    )

    assert resp.status_code == 400
    assert any(
        f["message"] == f"Добавьте раздел „{SECTION}“"
        for f in resp.json()["error"]["fields"]
    )


# --- Публикация и снятие (ФТ-25, ФТ-27) -------------------------------------


def test_publish_without_photo_blocked(admin_user, db_session, geo):
    """TC-E06: публикация без фото → 409 publication_blocked, поле photos."""
    client = _admin_client(db_session, admin_user)
    created = _create(client, geo)

    resp = client.post(f"/api/v1/admin/excursions/{created['id']}/publish")

    assert resp.status_code == 409
    error = resp.json()["error"]
    assert error["code"] == "publication_blocked"
    assert error["message"] == "Публикация невозможна: заполните обязательные поля"
    assert any(
        f["field"] == "photos" and f["message"] == "Добавьте хотя бы одно фото"
        for f in error["fields"]
    )


def test_publish_success_and_visible_in_search(admin_user, db_session, geo):
    """TC-E07: после фото публикация проходит, экскурсия видна в поиске (ФТ-25)."""
    client = _admin_client(db_session, admin_user)
    created = _create(client, geo)
    _add_photo(client, created["id"])

    published = client.post(f"/api/v1/admin/excursions/{created['id']}/publish")
    assert published.status_code == 200
    assert published.json()["status"] == "published"

    search = client.get(f"/api/v1/excursions?place_id={geo['place1']}")
    assert search.status_code == 200
    assert created["id"] in [item["id"] for item in search.json()["items"]]


def test_unpublish_hides_from_search(admin_user, db_session, geo):
    """TC-E08: снятие с публикации убирает экскурсию из поиска, данные остаются (ФТ-27)."""
    client = _admin_client(db_session, admin_user)
    created = _create(client, geo)
    _add_photo(client, created["id"])
    client.post(f"/api/v1/admin/excursions/{created['id']}/publish")

    resp = client.post(f"/api/v1/admin/excursions/{created['id']}/unpublish")
    assert resp.status_code == 200
    assert resp.json()["status"] == "draft"

    search = client.get(f"/api/v1/excursions?place_id={geo['place1']}")
    assert created["id"] not in [item["id"] for item in search.json()["items"]]

    admin_list = client.get("/api/v1/admin/excursions")
    assert created["id"] in [item["id"] for item in admin_list.json()["items"]]


# --- Правка (ФТ-26, ФТ-28) --------------------------------------------------


def test_patch_price_zero(admin_user, db_session, geo):
    """TC-E09: PATCH с ценой 0 → 400 «Цена должна быть больше 0»."""
    client = _admin_client(db_session, admin_user)
    created = _create(client, geo)

    resp = client.patch(
        f"/api/v1/admin/excursions/{created['id']}", json={"price_rub": 0}
    )

    assert resp.status_code == 400
    assert any(
        f["message"] == "Цена должна быть больше 0"
        for f in resp.json()["error"]["fields"]
    )


def test_dates_saved_utc_shown_local(admin_user, db_session, geo):
    """TC-E10: дата в UTC показывается по поясу города (ФТ-26)."""
    client = _admin_client(db_session, admin_user)
    created = _create(client, geo, dates=["2026-12-05T05:00:00Z"])
    _add_photo(client, created["id"])
    client.post(f"/api/v1/admin/excursions/{created['id']}/publish")

    card = client.get(f"/api/v1/excursions/{created['id']}")
    assert card.status_code == 200
    body = card.json()
    assert body["dates"][0]["starts_at"] == "2026-12-05T10:00:00+05:00"
    assert body["dates"][0]["timezone"] == "Asia/Yekaterinburg"


# --- Чтение одной экскурсии -------------------------------------------------


def test_get_excursion_includes_description_and_photos(admin_user, db_session, geo):
    """TC-E13: GET /admin/excursions/{id} возвращает описание и фото."""
    client = _admin_client(db_session, admin_user)
    created = _create(client, geo)
    photo = _add_photo(client, created["id"])

    resp = client.get(f"/api/v1/admin/excursions/{created['id']}")
    assert resp.status_code == 200
    body = resp.json()
    assert body["description"] == f"Текст экскурсии. {SECTION}: входной билет не входит."
    assert body["photos"] == [{"id": photo["id"], "url": photo["url"], "alt": photo["alt"]}]


def test_delete_photo_removes_it(admin_user, db_session, geo):
    """TC-E14: DELETE /admin/excursions/{id}/photos/{photo_id} удаляет фото."""
    client = _admin_client(db_session, admin_user)
    created = _create(client, geo)
    photo = _add_photo(client, created["id"])

    resp = client.delete(f"/api/v1/admin/excursions/{created['id']}/photos/{photo['id']}")
    assert resp.status_code == 204

    detail = client.get(f"/api/v1/admin/excursions/{created['id']}")
    assert detail.json()["photos"] == []


def test_add_photo_limit_10(admin_user, db_session, geo):
    """TC-E15: нельзя добавить более 10 фото к одной экскурсии."""
    client = _admin_client(db_session, admin_user)
    created = _create(client, geo)

    for _ in range(10):
        _add_photo(client, created["id"])

    resp = client.post(
        f"/api/v1/admin/excursions/{created['id']}/photos",
        data={"alt": "лишнее"},
        files={"file": ("cover.png", BytesIO(PHOTO_BYTES), "image/png")},
    )
    assert resp.status_code == 400
    assert any(
        f["message"] == "Можно загрузить не более 10 фото"
        for f in resp.json()["error"]["fields"]
    )


# --- Список и защита --------------------------------------------------------


def test_admin_list_includes_draft(admin_user, db_session, geo):
    """TC-E11: список админа показывает черновики (А-2)."""
    client = _admin_client(db_session, admin_user)
    created = _create(client, geo)

    resp = client.get("/api/v1/admin/excursions")
    assert resp.status_code == 200
    item = next(i for i in resp.json()["items"] if i["id"] == created["id"])
    assert item["status"] == "draft"


def test_admin_excursions_requires_session(db_session):
    """TC-E12: без сессии админский список → 401 (НФТ-3)."""
    client = _client(db_session)
    assert client.get("/api/v1/admin/excursions").status_code == 401
