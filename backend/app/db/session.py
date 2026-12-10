"""Движок и фабрика сессий SQLAlchemy.

Синхронный SQLAlchemy 2.0 выбран в `docs/architecture.md` §11.2.
Подключение ленивое: создание движка не открывает соединение.
"""

from collections.abc import Iterator

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import get_settings

engine = create_engine(get_settings().database_url, future=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


def get_session() -> Iterator[Session]:
    """Зависимость FastAPI: сессия на запрос.

    Транзакция фиксируется после успешного ответа; при ошибке в обработчике
    исключение проходит через `yield`, коммит не выполняется, а контекст
    закрывает сессию с откатом.
    """
    with SessionLocal() as session:
        yield session
        session.commit()
