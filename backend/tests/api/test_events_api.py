"""API-тесты журнала событий гостя (T-009, ФТ-33).

Тесты написаны до реализации (красный коммит): первый прогон должен упасть
из-за отсутствия эндпоинта `/events` и таблицы `guest_event`.

Ожидания — `docs/api.md` §5, БП-13.
"""

from datetime import UTC, datetime

from app.core.clock import get_now
from app.db.session import get_session
from app.main import create_app
from fastapi.testclient import TestClient
from sqlalchemy import text

FIXED_NOW = datetime(2026, 11, 27, 5, 0, tzinfo=UTC)


def _client(db_session) -> TestClient:
    app = create_app()
    app.dependency_overrides[get_session] = lambda: db_session
    app.dependency_overrides[get_now] = lambda: FIXED_NOW
    return TestClient(app)


def test_card_open_event_recorded(db_session, dataset_a):
    """TC-G01: card_open пишется в guest_event (ФТ-33)."""
    client = _client(db_session)
    resp = client.post(
        "/api/v1/events",
        json={"type": "card_open", "excursion_id": dataset_a["A1"]},
    )

    assert resp.status_code == 204
    row = db_session.execute(
        text("SELECT type, excursion_id FROM guest_event ORDER BY id DESC LIMIT 1")
    ).one()
    assert row.type == "card_open"
    assert row.excursion_id == dataset_a["A1"]


def test_contact_click_event_recorded(db_session, dataset_a):
    """TC-G02: contact_click пишется в guest_event."""
    client = _client(db_session)
    resp = client.post(
        "/api/v1/events",
        json={"type": "contact_click", "excursion_id": dataset_a["A2"]},
    )

    assert resp.status_code == 204
    row = db_session.execute(
        text("SELECT type FROM guest_event ORDER BY id DESC LIMIT 1")
    ).one()
    assert row.type == "contact_click"


def test_compare_open_without_excursion(db_session):
    """TC-G03: compare_open без excursion_id допустим."""
    client = _client(db_session)
    resp = client.post("/api/v1/events", json={"type": "compare_open"})

    assert resp.status_code == 204
    row = db_session.execute(
        text("SELECT type, excursion_id FROM guest_event ORDER BY id DESC LIMIT 1")
    ).one()
    assert row.type == "compare_open"
    assert row.excursion_id is None


def test_unknown_event_type(db_session):
    """TC-G04: неизвестный тип события → 400."""
    client = _client(db_session)
    resp = client.post("/api/v1/events", json={"type": "purchase"})

    assert resp.status_code == 400
    assert resp.json()["error"]["code"] == "validation_failed"


def test_event_rejects_personal_data(db_session):
    """TC-G05: лишние поля (персональные данные) → 400 (БП-13)."""
    client = _client(db_session)
    resp = client.post(
        "/api/v1/events",
        json={"type": "card_open", "email": "guest@example.com", "ip": "1.2.3.4"},
    )

    assert resp.status_code == 400
    assert resp.json()["error"]["code"] == "validation_failed"


def test_guest_event_has_no_personal_columns(db_session):
    """TC-G06: в таблице guest_event нет колонок с персональными данными."""
    rows = db_session.execute(
        text(
            "SELECT column_name FROM information_schema.columns "
            "WHERE table_name = 'guest_event'"
        )
    ).all()
    columns = {row.column_name for row in rows}

    assert columns == {"id", "type", "excursion_id", "created_at"}
    assert not {"email", "ip", "cookie", "user_agent"} & columns
