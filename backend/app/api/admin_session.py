"""Роутер администратора: вход, проверка сессии, выход.

`api.md` §6.
"""

from datetime import datetime
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Cookie, Depends, Response
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.api.dependencies import require_admin
from app.core.clock import get_now
from app.core.errors import (
    DomainValidationError,
    FieldError,
    GENERIC_MESSAGE,
    InvalidCredentialsError,
    LockedError,
)
from app.db.repositories import admin_session as repository
from app.db.session import get_session
from app.domain.admin_session import Authenticator, SessionPolicy

router = APIRouter(prefix="/admin")

SessionDep = Annotated[Session, Depends(get_session)]
NowDep = Annotated[datetime, Depends(get_now)]


class _LoginIn(BaseModel):
    email: str
    password: str


class _AdminOut(BaseModel):
    email: str


@router.post("/session", response_model=_AdminOut)
def login(
    body: _LoginIn,
    response: Response,
    session: SessionDep,
    now: NowDep,
) -> dict[str, object]:
    """Вход администратора по email/паролю."""
    raise NotImplementedError


@router.get("/session", response_model=_AdminOut)
def check_session(admin: Annotated[object, Depends(require_admin)]) -> dict[str, object]:
    """Проверить действующую сессию."""
    raise NotImplementedError


@router.delete("/session", status_code=204)
def logout(
    response: Response,
    admin: Annotated[object, Depends(require_admin)],
    session: SessionDep,
    session_id: Annotated[str | None, Cookie(alias="tropa_session")] = None,
) -> None:
    """Выйти и удалить сессию."""
    raise NotImplementedError


# Временные заглушки для проверки НФТ-3 (T-006); будут заменены в Б-5/Б-6.
@router.get("/excursions", dependencies=[Depends(require_admin)], status_code=200)
def _admin_excursions_stub() -> dict[str, object]:
    return {}


@router.post("/agencies", dependencies=[Depends(require_admin)], status_code=200)
def _admin_agencies_stub() -> dict[str, object]:
    return {}


@router.get("/audit", dependencies=[Depends(require_admin)], status_code=200)
def _admin_audit_stub() -> dict[str, object]:
    return {}
