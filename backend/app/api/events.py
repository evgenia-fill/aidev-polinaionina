"""Роутер гостевых событий: `POST /events` (`api.md` §5, ФТ-33).

Событие пишется без персональных данных (БП-13). Ошибка записи журнала не
ломает сценарий: ответ всё равно `204`, ошибка уходит в серверный лог.
"""

from __future__ import annotations

import logging
from typing import Annotated

from fastapi import APIRouter, Depends, Response, status
from pydantic import BaseModel, ConfigDict
from sqlalchemy.orm import Session

from app.db.repositories import audit as repository
from app.db.session import get_session
from app.domain.audit import validate_event_type

logger = logging.getLogger(__name__)

router = APIRouter()

SessionDep = Annotated[Session, Depends(get_session)]


class EventIn(BaseModel):
    """Тело `POST /events`: только тип и необязательный id экскурсии."""

    model_config = ConfigDict(extra="forbid")

    type: str
    excursion_id: int | None = None


@router.post(
    "/events",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
)
def create_event(body: EventIn, session: SessionDep) -> Response:
    """Записать событие гостя (ФТ-33)."""
    event_type = validate_event_type(body.type)
    excursion_id = body.excursion_id
    if excursion_id is not None and not repository.excursion_exists(
        session, excursion_id
    ):
        excursion_id = None

    try:
        repository.record_guest_event(
            session, type=event_type, excursion_id=excursion_id
        )
    except Exception:  # noqa: BLE001 - журнал не должен ломать сценарий
        logger.exception("Не удалось записать событие гостя")
        session.rollback()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
