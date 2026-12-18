import datetime as dt

from sqlalchemy import (
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, in_list_sql
from app.db.models.trip import Trip

UNASSIGNED_REASONS = (
    "addressNotRecognized",
    "tooBigForAnyType",
    "unreachable",
    "notEnoughCouriers",
)


class Plan(Base):
    __tablename__ = "plans"
    __table_args__ = (
        CheckConstraint(
            "cost_weight >= 0 AND cost_weight <= 1 AND time_weight >= 0 AND time_weight <= 1"
            " AND cost_weight + time_weight = 1",
            name="weights_valid",
        ),
        CheckConstraint(
            "total_cost >= 0 AND avg_delivery_minutes >= 0", name="metrics_non_negative"
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    delivery_date: Mapped[dt.date] = mapped_column(Date, unique=True)
    created_at: Mapped[dt.datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    algorithm: Mapped[str] = mapped_column(String(30))
    couriers_used_walk: Mapped[int] = mapped_column(Integer, default=0)
    couriers_used_bike: Mapped[int] = mapped_column(Integer, default=0)
    couriers_used_car: Mapped[int] = mapped_column(Integer, default=0)
    available_count: Mapped[int] = mapped_column(Integer, default=0)
    total_trip_minutes: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    cost_weight: Mapped[float] = mapped_column(
        Numeric(3, 2, asdecimal=False), default=0.5, server_default="0.50"
    )
    time_weight: Mapped[float] = mapped_column(
        Numeric(3, 2, asdecimal=False), default=0.5, server_default="0.50"
    )
    total_cost: Mapped[float] = mapped_column(
        Numeric(12, 2, asdecimal=False), default=0, server_default="0"
    )
    avg_delivery_minutes: Mapped[float] = mapped_column(
        Numeric(7, 1, asdecimal=False), default=0, server_default="0"
    )
    shortage_walk: Mapped[int | None] = mapped_column(Integer)
    shortage_bike: Mapped[int | None] = mapped_column(Integer)
    shortage_car: Mapped[int | None] = mapped_column(Integer)

    trips: Mapped[list[Trip]] = relationship(
        back_populates="plan", cascade="all, delete-orphan", order_by="Trip.id"
    )
    unassigned: Mapped[list["PlanUnassigned"]] = relationship(
        cascade="all, delete-orphan", order_by="PlanUnassigned.parcel_id"
    )


class PlanUnassigned(Base):
    __tablename__ = "plan_unassigned"
    __table_args__ = (
        CheckConstraint(in_list_sql("reason", UNASSIGNED_REASONS), name="reason_valid"),
    )

    plan_id: Mapped[int] = mapped_column(
        ForeignKey("plans.id", ondelete="CASCADE"), primary_key=True
    )
    parcel_id: Mapped[str] = mapped_column(
        ForeignKey("parcels.id", ondelete="CASCADE"), primary_key=True
    )
    reason: Mapped[str] = mapped_column(String(30))
