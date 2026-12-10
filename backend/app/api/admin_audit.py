"""Роутер администратора: журнал действий (`GET /admin/audit`, `api.md` §9).

Журнал append-only: маршрутов на изменение и удаление нет (ФТ-30).
"""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.api.dependencies import require_admin
from app.db.repositories import audit as repository
from app.db.session import get_session

router = APIRouter(prefix="/admin", dependencies=[Depends(require_admin)])

SessionDep = Annotated[Session, Depends(get_session)]


class AuditItemOut(BaseModel):
    id: int
    action: str
    entity_type: str
    entity_id: int
    admin_email: str
    created_at: str


class AuditListOut(BaseModel):
    items: list[AuditItemOut]
    total: int
    page: int
    per_page: int


@router.get("/audit", response_model=AuditListOut)
def get_audit(
    session: SessionDep,
    entity_type: Annotated[str | None, Query()] = None,
    page: Annotated[int, Query(ge=1)] = 1,
) -> AuditListOut:
    """Страница журнала действий администратора (ФТ-30)."""
    rows, total = repository.list_audit(
        session, entity_type=entity_type, page=page
    )
    return AuditListOut(
        items=[
            AuditItemOut(
                id=row.id,
                action=row.action,
                entity_type=row.entity_type,
                entity_id=row.entity_id,
                admin_email=row.admin_email,
                created_at=row.created_at.isoformat(),
            )
            for row in rows
        ],
        total=total,
        page=page,
        per_page=repository.AUDIT_PER_PAGE,
    )
