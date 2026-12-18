"""Модели SQLAlchemy.

Схема повторяет `docs/data-model.md` §3. Таблицы каталога читаются гостевыми
фичами; `admin_user` и `admin_session` добавлены блоком Б-4.
"""

from datetime import datetime
from uuid import UUID

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    SmallInteger,
    Text,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    """База декларативных моделей."""


class Country(Base):
    __tablename__ = "country"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(Text, nullable=False, unique=True)


class City(Base):
    __tablename__ = "city"
    __table_args__ = (UniqueConstraint("country_id", "name", name="city_country_name_key"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    country_id: Mapped[int] = mapped_column(ForeignKey("country.id"), nullable=False)
    name: Mapped[str] = mapped_column(Text, nullable=False)
    timezone: Mapped[str] = mapped_column(Text, nullable=False)


class Place(Base):
    __tablename__ = "place"
    __table_args__ = (UniqueConstraint("city_id", "name", name="place_city_name_key"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    city_id: Mapped[int] = mapped_column(ForeignKey("city.id"), nullable=False)
    name: Mapped[str] = mapped_column(Text, nullable=False)


class Agency(Base):
    __tablename__ = "agency"
    __table_args__ = (
        CheckConstraint(
            "phone IS NOT NULL OR email IS NOT NULL OR website IS NOT NULL",
            name="agency_contact_required",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(Text, nullable=False)
    phone: Mapped[str | None] = mapped_column(Text)
    email: Mapped[str | None] = mapped_column(Text)
    website: Mapped[str | None] = mapped_column(Text)


class Excursion(Base):
    __tablename__ = "excursion"
    __table_args__ = (
        CheckConstraint("price_rub > 0", name="excursion_price_positive"),
        CheckConstraint("duration_hours > 0", name="excursion_duration_positive"),
        CheckConstraint("status IN ('draft','published')", name="excursion_status_known"),
        Index("excursion_status_idx", "status"),
        Index("excursion_status_price_idx", "status", "price_rub"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    agency_id: Mapped[int] = mapped_column(ForeignKey("agency.id"), nullable=False)
    title: Mapped[str] = mapped_column(Text, nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    price_rub: Mapped[int] = mapped_column(Integer, nullable=False)
    duration_hours: Mapped[int] = mapped_column(Integer, nullable=False)
    has_meal: Mapped[bool] = mapped_column(Boolean, nullable=False)
    status: Mapped[str] = mapped_column(Text, nullable=False, server_default="draft")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class ExcursionPlace(Base):
    __tablename__ = "excursion_place"
    __table_args__ = (
        CheckConstraint("position > 0", name="excursion_place_position_positive"),
        UniqueConstraint("excursion_id", "position", name="excursion_place_position_key"),
        Index("excursion_place_place_idx", "place_id"),
    )

    excursion_id: Mapped[int] = mapped_column(
        ForeignKey("excursion.id", ondelete="CASCADE"), primary_key=True
    )
    place_id: Mapped[int] = mapped_column(ForeignKey("place.id"), primary_key=True)
    position: Mapped[int] = mapped_column(Integer, nullable=False)


class ExcursionDate(Base):
    __tablename__ = "excursion_date"
    __table_args__ = (
        UniqueConstraint("excursion_id", "starts_at", name="excursion_date_starts_key"),
        Index("excursion_date_starts_idx", "starts_at"),
        Index("excursion_date_exc_starts_idx", "excursion_id", "starts_at"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    excursion_id: Mapped[int] = mapped_column(
        ForeignKey("excursion.id", ondelete="CASCADE"), nullable=False
    )
    starts_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class Photo(Base):
    __tablename__ = "photo"
    __table_args__ = (
        CheckConstraint("position > 0", name="photo_position_positive"),
        UniqueConstraint("excursion_id", "position", name="photo_position_key"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    excursion_id: Mapped[int] = mapped_column(
        ForeignKey("excursion.id", ondelete="CASCADE"), nullable=False
    )
    url: Mapped[str] = mapped_column(Text, nullable=False)
    alt: Mapped[str | None] = mapped_column(Text)
    position: Mapped[int] = mapped_column(Integer, nullable=False)


class Review(Base):
    __tablename__ = "review"
    __table_args__ = (
        CheckConstraint("score BETWEEN 1 AND 5", name="review_score_range"),
        Index("review_excursion_idx", "excursion_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    excursion_id: Mapped[int] = mapped_column(
        ForeignKey("excursion.id", ondelete="CASCADE"), nullable=False
    )
    score: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    text: Mapped[str | None] = mapped_column(Text)
    is_demo: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="true")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


class AdminUser(Base):
    __tablename__ = "admin_user"
    __table_args__ = (
        CheckConstraint("failed_attempts >= 0", name="admin_user_attempts_non_negative"),
        Index("admin_user_email_lower_uniq", text("lower(email)"), unique=True),
        Index("admin_user_locked_idx", "locked_until"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    email: Mapped[str] = mapped_column(Text, nullable=False)
    password_hash: Mapped[str] = mapped_column(Text, nullable=False)
    failed_attempts: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=0)
    locked_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


class AdminSession(Base):
    __tablename__ = "admin_session"
    __table_args__ = (Index("admin_session_expires_idx", "expires_at"),)

    id: Mapped[UUID] = mapped_column(primary_key=True)
    admin_user_id: Mapped[int] = mapped_column(
        ForeignKey("admin_user.id", ondelete="CASCADE"), nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    last_seen_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    admin_user: Mapped[AdminUser] = relationship("AdminUser")


class GuestEvent(Base):
    """Журнал событий гостя (ФТ-33). Только добавление, без персональных данных."""

    __tablename__ = "guest_event"
    __table_args__ = (
        CheckConstraint(
            "type IN ('card_open','contact_click','compare_open')",
            name="guest_event_type_known",
        ),
        Index("guest_event_created_idx", "created_at"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    type: Mapped[str] = mapped_column(Text, nullable=False)
    excursion_id: Mapped[int | None] = mapped_column(
        ForeignKey("excursion.id", ondelete="SET NULL")
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


class AdminAudit(Base):
    """Журнал действий администратора (ФТ-30). Только добавление."""

    __tablename__ = "admin_audit"
    __table_args__ = (Index("admin_audit_created_idx", "created_at"),)

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    admin_user_id: Mapped[int] = mapped_column(
        ForeignKey("admin_user.id"), nullable=False
    )
    action: Mapped[str] = mapped_column(Text, nullable=False)
    entity_type: Mapped[str] = mapped_column(Text, nullable=False)
    entity_id: Mapped[int] = mapped_column(Integer, nullable=False)
    payload: Mapped[dict[str, object] | None] = mapped_column(JSONB)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
