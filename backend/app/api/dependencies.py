"""Общие зависимости FastAPI.

`require_admin` защищает все маршруты `/api/v1/admin/*`.
"""

from datetime import datetime
from typing import Annotated
from uuid import UUID

from fastapi import Cookie, Depends
from sqlalchemy.orm import Session

from app.core.clock import get_now
from app.core.errors import UnauthorizedError
from app.db.models import AdminUser
from app.db.repositories import admin_session as repository
from app.db.session import get_session

SessionDep = Annotated[Session, Depends(get_session)]
NowDep = Annotated[datetime, Depends(get_now)]


def require_admin(
    tropa_session: Annotated[str | None, Cookie(alias="tropa_session")] = None,
    session: SessionDep = None,  # type: ignore[assignment]
    now: NowDep = None,  # type: ignore[assignment]
) -> AdminUser:
    """Проверить сессию администратора и вернуть учётную запись."""
    if tropa_session is None:
        raise UnauthorizedError()
    try:
        session_id = UUID(tropa_session)
    except ValueError:
        raise UnauthorizedError() from None

    admin_session = repository.find_valid_session(session, session_id, now)
    if admin_session is None:
        raise UnauthorizedError()
    return admin_session.admin_user


AdminDep = Annotated[AdminUser, Depends(require_admin)]
