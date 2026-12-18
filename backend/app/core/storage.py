"""Локальное хранение загруженных файлов.

В MVP фотографии сохраняются на диске в каталоге `uploads/` и отдаются
как статика по пути `/uploads/*`. При переходе на Object Storage достаточно
заменить этот модуль: URL останутся в `photo.url`.
"""

from __future__ import annotations

import uuid

from app.core.config import get_settings

_ALLOWED_TYPES = {
    "image/jpeg": "jpg",
    "image/png": "png",
    "image/webp": "webp",
}

MAX_FILE_SIZE = 10 * 1024 * 1024  # 10 МБ


class PhotoValidationError(Exception):
    """Неверный формат или размер файла."""


class PhotoStorageError(Exception):
    """Не удалось сохранить файл."""


def _extension(content_type: str | None) -> str:
    if content_type is None or content_type not in _ALLOWED_TYPES:
        raise PhotoValidationError("Допустимы только JPEG, PNG, WebP")
    return _ALLOWED_TYPES[content_type]


def save_excursion_photo(
    excursion_id: int,
    content: bytes,
    content_type: str | None,
) -> str:
    """Сохранить фото экскурсии и вернуть относительный URL.

    Файл кладётся в `uploads/excursions/<excursion_id>/<uuid>.<ext>`.
    """
    if len(content) > MAX_FILE_SIZE:
        raise PhotoValidationError("Размер файла не должен превышать 10 МБ")

    ext = _extension(content_type)
    settings = get_settings()
    directory = settings.uploads_dir / "excursions" / str(excursion_id)
    directory.mkdir(parents=True, exist_ok=True)

    filename = f"{uuid.uuid4().hex}.{ext}"
    path = directory / filename
    try:
        path.write_bytes(content)
    except OSError as exc:
        raise PhotoStorageError("Не удалось сохранить файл") from exc

    return f"{settings.uploads_base_url}/excursions/{excursion_id}/{filename}"


def delete_excursion_photo(url: str) -> None:
    """Удалить файл фото с диска, если он лежит внутри uploads_dir.

    Внешние URL игнорируются. Ошибки доступа к файлу не поднимаются —
    запись в БД всё равно удаляется вызывающим кодом.
    """
    settings = get_settings()
    if not url.startswith(settings.uploads_base_url):
        return
    relative = url[len(settings.uploads_base_url) :].lstrip("/")
    path = settings.uploads_dir / relative
    if not path.resolve().is_relative_to(settings.uploads_dir.resolve()):
        return
    try:
        path.unlink(missing_ok=True)
    except OSError:
        return
