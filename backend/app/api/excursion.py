"""Роутер карточки экскурсии."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException

router = APIRouter()


@router.get("/excursions/{excursion_id}")
def get_excursion(excursion_id: int) -> dict[str, object]:
    """Карточка экскурсии (заглушка для красного коммита)."""
    raise HTTPException(status_code=501, detail="Not implemented")
