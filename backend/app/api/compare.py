"""Роутер сравнения экскурсий."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException

router = APIRouter()


@router.get("/excursions/compare")
def get_compare(ids: str) -> dict[str, object]:
    """Сравнение экскурсий (заглушка для красного коммита)."""
    raise HTTPException(status_code=501, detail="Not implemented")
