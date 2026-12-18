import datetime as dt

from sqlalchemy import Boolean, Date, ForeignKey, Index, Integer, String, text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class Courier(Base):
    __tablename__ = "couriers"
    __table_args__ = (
        Index(
            "uq_couriers_phone_active",
            "phone",
            unique=True,
            postgresql_where=text("is_active"),
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    full_name: Mapped[str] = mapped_column(String(120))
    phone: Mapped[str] = mapped_column(String(13))
    type: Mapped[str] = mapped_column(ForeignKey("courier_types.type"))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, server_default="true")


class CourierAvailability(Base):

    __tablename__ = "courier_availability"

    courier_id: Mapped[int] = mapped_column(ForeignKey("couriers.id"), primary_key=True)
    date: Mapped[dt.date] = mapped_column(Date, primary_key=True)
