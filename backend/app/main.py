"""Сборка приложения FastAPI.

Здесь только подключение роутеров и единый обработчик ошибок `api.md` §0.
Бизнес-логики нет.
"""

import logging

from fastapi import APIRouter, FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from app.api import admin_audit as admin_audit_api
from app.api import admin_catalog as admin_catalog_api
from app.api import admin_excursion as admin_excursion_api
from app.api import admin_session as admin_session_api
from app.api import compare as compare_api
from app.api import events as events_api
from app.api import excursion as excursion_api
from app.api import search as search_api
from app.core.config import get_settings
from app.core.errors import (
    GENERIC_MESSAGE,
    INTERNAL_MESSAGE,
    ApiError,
    DomainValidationError,
    FieldError,
)

logger = logging.getLogger(__name__)

API_PREFIX = "/api/v1"

ROUTERS: tuple[APIRouter, ...] = (
    search_api.router,
    compare_api.router,
    excursion_api.router,
    events_api.router,
    admin_catalog_api.router,
    admin_excursion_api.router,
    admin_audit_api.router,
    admin_session_api.router,
)


def create_app() -> FastAPI:
    """Собрать приложение."""
    app = FastAPI(title="Тропа API", version="0.1.0")

    settings = get_settings()
    settings.uploads_dir.mkdir(parents=True, exist_ok=True)
    app.mount(
        settings.uploads_base_url,
        StaticFiles(directory=settings.uploads_dir),
        name="uploads",
    )

    for router in ROUTERS:
        app.include_router(router, prefix=API_PREFIX)

    @app.exception_handler(ApiError)
    async def handle_api_error(request: Request, exc: ApiError) -> JSONResponse:
        return JSONResponse(status_code=exc.status_code, content={"error": exc.to_dict()})

    @app.exception_handler(RequestValidationError)
    async def handle_request_validation(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        fields = [
            FieldError(field=str(error["loc"][-1]) if error.get("loc") else "body",
                       message=GENERIC_MESSAGE)
            for error in exc.errors()
        ]
        error = DomainValidationError(fields)
        return JSONResponse(status_code=error.status_code, content={"error": error.to_dict()})

    @app.exception_handler(Exception)
    async def handle_unexpected(request: Request, exc: Exception) -> JSONResponse:
        logger.exception("Необработанная ошибка: %s", exc)
        return JSONResponse(
            status_code=500,
            content={
                "error": {
                    "code": "internal_error",
                    "message": INTERNAL_MESSAGE,
                    "fields": [],
                }
            },
        )

    return app


app = create_app()
