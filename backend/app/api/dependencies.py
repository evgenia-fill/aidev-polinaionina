"""Общие зависимости FastAPI.

`require_admin` защищает все маршруты `/api/v1/admin/*`.
"""

from fastapi import Depends
from sqlalchemy.orm import Session

from app.core.clock import get_now
from app.core.errors import UnauthorizedError
from app.db.repositories import admin_session as repository
from app.db.session import get_session


def require_admin(
    session: Session = Depends(get_session),
    now: object = Depends(get_now),
) -> object:
    """Проверить сессию администратора и вернуть учётную запись."""
    raise UnauthorizedError()
