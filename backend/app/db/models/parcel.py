import datetime as dt

from sqlalchemy import CheckConstraint, Date, DateTime, Float, Index, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, in_list_sql

PRIORITIES = ("medium", "high")
PARCEL_STATUSES = ("new", "assigned", "delivered", "failed")


class Parcel(Base):
    __tablename__ = "parcels"
    __table_args__ = (
        CheckConstraint(in_list_sql("priority", PRIORITIES), name="priority_valid"),
        CheckConstraint(in_list_sql("status", PARCEL_STATUSES), name="status_valid"),
        CheckConstraint(
            "weight_kg > 0 AND length_cm > 0 AND width_cm > 0 AND height_cm > 0",
            name="size_positive",
        ),
        CheckConstraint("(lat IS NULL) = (lng IS NULL)", name="coordinates_pair"),
        Index("ix_parcels_delivery_date", "delivery_date"),
        Index("ix_parcels_status", "status"),
    )

    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    delivery_date: Mapped[dt.date] = mapped_column(Date)
    address: Mapped[str] = mapped_column(String(200))
    city: Mapped[str] = mapped_column(String(80))
    lat: Mapped[float | None] = mapped_column(Float)
    lng: Mapped[float | None] = mapped_column(Float)
    weight_kg: Mapped[float] = mapped_column(Float)
    length_cm: Mapped[float] = mapped_column(Float)
    width_cm: Mapped[float] = mapped_column(Float)
    height_cm: Mapped[float] = mapped_column(Float)
    priority: Mapped[str] = mapped_column(String(10), default="medium", server_default="medium")
    status: Mapped[str] = mapped_column(String(10), default="new", server_default="new")
    failure_reason: Mapped[str | None] = mapped_column(String(30))
    failure_comment: Mapped[str | None] = mapped_column(String(200))
    status_changed_at: Mapped[dt.datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[dt.datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
