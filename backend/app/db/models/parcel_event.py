import datetime as dt

from sqlalchemy import CheckConstraint, Date, DateTime, ForeignKey, Index, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, in_list_sql

PARCEL_EVENTS = ("created", "assigned", "delivered", "failed", "reset", "rescheduled")


class ParcelEvent(Base):
    __tablename__ = "parcel_events"
    __table_args__ = (
        CheckConstraint(in_list_sql("event", PARCEL_EVENTS), name="event_valid"),
        Index("ix_parcel_events_parcel_id", "parcel_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    parcel_id: Mapped[str] = mapped_column(ForeignKey("parcels.id", ondelete="CASCADE"))
    event: Mapped[str] = mapped_column(String(12))
    from_date: Mapped[dt.date | None] = mapped_column(Date)
    to_date: Mapped[dt.date | None] = mapped_column(Date)
    reason: Mapped[str | None] = mapped_column(String(30))
    comment: Mapped[str | None] = mapped_column(String(200))
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    created_at: Mapped[dt.datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
