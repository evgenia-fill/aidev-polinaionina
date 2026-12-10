"""SQL журналов: события гостя и действия администратора (ФТ-30, ФТ-33).

Только вставка и чтение. API на изменение и удаление нет (append-only).
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.models import AdminAudit, AdminUser, Excursion, GuestEvent

AUDIT_PER_PAGE = 20


@dataclass(frozen=True)
class AuditRow:
    id: int
    action: str
    entity_type: str
    entity_id: int
    admin_email: str
    created_at: datetime


def excursion_exists(session: Session, excursion_id: int) -> bool:
    return session.get(Excursion, excursion_id) is not None


def record_guest_event(
    session: Session, *, type: str, excursion_id: int | None
) -> GuestEvent:
    """Записать событие гостя без персональных данных (БП-13)."""
    event = GuestEvent(type=type, excursion_id=excursion_id)
    session.add(event)
    session.flush()
    return event


def record_admin_action(
    session: Session,
    *,
    admin_user_id: int,
    action: str,
    entity_type: str,
    entity_id: int,
    payload: dict[str, object] | None = None,
) -> AdminAudit:
    """Записать действие администратора (ФТ-30)."""
    record = AdminAudit(
        admin_user_id=admin_user_id,
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        payload=payload,
    )
    session.add(record)
    session.flush()
    return record


def list_audit(
    session: Session,
    *,
    entity_type: str | None,
    page: int,
    per_page: int = AUDIT_PER_PAGE,
) -> tuple[list[AuditRow], int]:
    """Страница журнала действий администратора (api.md §9)."""
    conditions = []
    if entity_type is not None:
        conditions.append(AdminAudit.entity_type == entity_type)

    statement = (
        select(
            AdminAudit.id,
            AdminAudit.action,
            AdminAudit.entity_type,
            AdminAudit.entity_id,
            AdminUser.email.label("admin_email"),
            AdminAudit.created_at,
        )
        .join(AdminUser, AdminUser.id == AdminAudit.admin_user_id)
        .where(*conditions)
        .order_by(AdminAudit.id.desc())
        .limit(per_page)
        .offset((page - 1) * per_page)
    )
    rows = session.execute(statement).all()
    total = session.execute(
        select(func.count()).select_from(AdminAudit).where(*conditions)
    ).scalar_one()

    items = [
        AuditRow(
            id=row.id,
            action=row.action,
            entity_type=row.entity_type,
            entity_id=row.entity_id,
            admin_email=row.admin_email,
            created_at=row.created_at,
        )
        for row in rows
    ]
    return items, int(total)
