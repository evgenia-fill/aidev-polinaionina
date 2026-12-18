"""Проверка миграций: `alembic upgrade head` создаёт все таблицы MVP.

Тесты API строят схему из моделей, поэтому миграция проверяется отдельно:
создаётся временная база, применяется `upgrade head`, затем `downgrade base`.
"""

from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.engine import URL, make_url

from tests.conftest import TEST_DATABASE_URL

BACKEND_DIR = Path(__file__).resolve().parents[1]
MIGRATION_DB = "tropa_migration_test"

EXPECTED_TABLES = {
    "country",
    "city",
    "place",
    "agency",
    "excursion",
    "excursion_place",
    "excursion_date",
    "photo",
    "review",
    "admin_user",
    "admin_session",
    # Б-6 (T-009): журналы событий гостя и действий администратора.
    "guest_event",
    "admin_audit",
}


def _drop_database(url: URL) -> None:
    admin = create_engine(url.set(database="postgres"), isolation_level="AUTOCOMMIT")
    with admin.connect() as connection:
        connection.execute(text(f'DROP DATABASE IF EXISTS "{MIGRATION_DB}"'))
    admin.dispose()


def test_migration_creates_read_tables() -> None:
    url = make_url(TEST_DATABASE_URL).set(database=MIGRATION_DB)

    admin = create_engine(url.set(database="postgres"), isolation_level="AUTOCOMMIT")
    with admin.connect() as connection:
        connection.execute(text(f'DROP DATABASE IF EXISTS "{MIGRATION_DB}"'))
        connection.execute(text(f'CREATE DATABASE "{MIGRATION_DB}"'))
    admin.dispose()

    config = Config(str(BACKEND_DIR / "alembic.ini"))
    config.set_main_option("script_location", str(BACKEND_DIR / "migrations"))
    config.set_main_option("sqlalchemy.url", url.render_as_string(hide_password=False))

    engine = create_engine(url)
    try:
        command.upgrade(config, "head")
        tables = set(inspect(engine).get_table_names()) - {"alembic_version"}
        assert tables == EXPECTED_TABLES

        command.downgrade(config, "base")
        remaining = set(inspect(engine).get_table_names()) - {"alembic_version"}
        assert remaining == set()
    finally:
        engine.dispose()
        _drop_database(url)
