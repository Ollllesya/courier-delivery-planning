import datetime as dt
from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, Index, Integer, Time
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.db.models.plan import Plan


class Trip(Base):
    __tablename__ = "trips"
    __table_args__ = (Index("ix_trips_courier_id", "courier_id"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    plan_id: Mapped[int] = mapped_column(ForeignKey("plans.id", ondelete="CASCADE"))
    courier_id: Mapped[int] = mapped_column(ForeignKey("couriers.id"))
    depot_id: Mapped[int] = mapped_column(ForeignKey("depots.id"))
    number: Mapped[int] = mapped_column(Integer)
    start_time: Mapped[dt.time] = mapped_column(Time)
    end_time: Mapped[dt.time] = mapped_column(Time)

    plan: Mapped["Plan"] = relationship(back_populates="trips")
    stops: Mapped[list["TripStop"]] = relationship(
        cascade="all, delete-orphan", order_by="TripStop.stop_order"
    )


class TripStop(Base):
    __tablename__ = "trip_stops"
    __table_args__ = (Index("ix_trip_stops_trip_id_stop_order", "trip_id", "stop_order"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    trip_id: Mapped[int] = mapped_column(ForeignKey("trips.id", ondelete="CASCADE"))
    parcel_id: Mapped[str] = mapped_column(ForeignKey("parcels.id"))
    stop_order: Mapped[int] = mapped_column(Integer)
