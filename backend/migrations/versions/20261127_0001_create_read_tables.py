"""Читаемые таблицы фичи «Поиск и фильтры» (Б-1)

Создаются только таблицы чтения из `docs/data-model.md` §3.3 и индексы под
поиск. Админские таблицы, журналы и события в эту миграцию не входят.

Revision ID: 20261127_0001
Revises:
Create Date: 2026-11-27
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20261127_0001"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "country",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.Text(), nullable=False, unique=True),
    )

    op.create_table(
        "city",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("country_id", sa.Integer(), sa.ForeignKey("country.id"), nullable=False),
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("timezone", sa.Text(), nullable=False),
        sa.UniqueConstraint("country_id", "name", name="city_country_name_key"),
    )

    op.create_table(
        "place",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("city_id", sa.Integer(), sa.ForeignKey("city.id"), nullable=False),
        sa.Column("name", sa.Text(), nullable=False),
        sa.UniqueConstraint("city_id", "name", name="place_city_name_key"),
    )

    op.create_table(
        "agency",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("phone", sa.Text()),
        sa.Column("email", sa.Text()),
        sa.Column("website", sa.Text()),
        sa.CheckConstraint(
            "phone IS NOT NULL OR email IS NOT NULL OR website IS NOT NULL",
            name="agency_contact_required",
        ),
    )

    op.create_table(
        "excursion",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("agency_id", sa.Integer(), sa.ForeignKey("agency.id"), nullable=False),
        sa.Column("title", sa.Text(), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("price_rub", sa.Integer(), nullable=False),
        sa.Column("duration_hours", sa.Integer(), nullable=False),
        sa.Column("has_meal", sa.Boolean(), nullable=False),
        sa.Column("status", sa.Text(), nullable=False, server_default="draft"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.text("now()")),
        sa.Column("published_at", sa.DateTime(timezone=True)),
        sa.CheckConstraint("price_rub > 0", name="excursion_price_positive"),
        sa.CheckConstraint("duration_hours > 0", name="excursion_duration_positive"),
        sa.CheckConstraint("status IN ('draft','published')", name="excursion_status_known"),
    )

    op.create_table(
        "excursion_place",
        sa.Column("excursion_id", sa.Integer(),
                  sa.ForeignKey("excursion.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("place_id", sa.Integer(), sa.ForeignKey("place.id"), primary_key=True),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.CheckConstraint("position > 0", name="excursion_place_position_positive"),
        sa.UniqueConstraint("excursion_id", "position", name="excursion_place_position_key"),
    )

    op.create_table(
        "excursion_date",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("excursion_id", sa.Integer(),
                  sa.ForeignKey("excursion.id", ondelete="CASCADE"), nullable=False),
        sa.Column("starts_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("excursion_id", "starts_at", name="excursion_date_starts_key"),
    )

    op.create_table(
        "photo",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("excursion_id", sa.Integer(),
                  sa.ForeignKey("excursion.id", ondelete="CASCADE"), nullable=False),
        sa.Column("url", sa.Text(), nullable=False),
        sa.Column("alt", sa.Text()),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.CheckConstraint("position > 0", name="photo_position_positive"),
        sa.UniqueConstraint("excursion_id", "position", name="photo_position_key"),
    )

    op.create_table(
        "review",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("excursion_id", sa.Integer(),
                  sa.ForeignKey("excursion.id", ondelete="CASCADE"), nullable=False),
        sa.Column("score", sa.SmallInteger(), nullable=False),
        sa.Column("text", sa.Text()),
        sa.Column("is_demo", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.text("now()")),
        sa.CheckConstraint("score BETWEEN 1 AND 5", name="review_score_range"),
    )

    op.create_index("excursion_status_idx", "excursion", ["status"])
    op.create_index("excursion_status_price_idx", "excursion", ["status", "price_rub"])
    op.create_index("excursion_place_place_idx", "excursion_place", ["place_id"])
    op.create_index("excursion_date_starts_idx", "excursion_date", ["starts_at"])
    op.create_index("excursion_date_exc_starts_idx", "excursion_date",
                    ["excursion_id", "starts_at"])
    op.create_index("review_excursion_idx", "review", ["excursion_id"])


def downgrade() -> None:
    op.drop_index("review_excursion_idx", table_name="review")
    op.drop_index("excursion_date_exc_starts_idx", table_name="excursion_date")
    op.drop_index("excursion_date_starts_idx", table_name="excursion_date")
    op.drop_index("excursion_place_place_idx", table_name="excursion_place")
    op.drop_index("excursion_status_price_idx", table_name="excursion")
    op.drop_index("excursion_status_idx", table_name="excursion")

    op.drop_table("review")
    op.drop_table("photo")
    op.drop_table("excursion_date")
    op.drop_table("excursion_place")
    op.drop_table("excursion")
    op.drop_table("agency")
    op.drop_table("place")
    op.drop_table("city")
    op.drop_table("country")
