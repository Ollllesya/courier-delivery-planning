import datetime as dt

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, in_list_sql

ROLES = ("dispatcher", "courier")


class User(Base):
    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint(in_list_sql("role", ROLES), name="role_valid"),
        CheckConstraint(
            "(role = 'dispatcher' AND login IS NOT NULL AND courier_id IS NULL)"
            " OR (role = 'courier' AND phone IS NOT NULL AND courier_id IS NOT NULL)",
            name="role_fields",
        ),
        Index("uq_users_login", "login", unique=True),
        Index("uq_users_phone_active", "phone", unique=True, postgresql_where=text("is_active")),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    login: Mapped[str | None] = mapped_column(String(64))
    phone: Mapped[str | None] = mapped_column(String(13))
    password_hash: Mapped[str] = mapped_column(String(100))
    role: Mapped[str] = mapped_column(String(12))
    full_name: Mapped[str] = mapped_column(String(120))
    courier_id: Mapped[int | None] = mapped_column(ForeignKey("couriers.id"))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, server_default="true")
    token_version: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    must_change_password: Mapped[bool] = mapped_column(
        Boolean, default=False, server_default="false"
    )
    temp_password_expires_at: Mapped[dt.datetime | None] = mapped_column(DateTime(timezone=True))
    last_login_at: Mapped[dt.datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[dt.datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
