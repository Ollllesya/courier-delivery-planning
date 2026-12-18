from sqlalchemy import CheckConstraint, Float, Integer, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, in_list_sql

COURIER_TYPES = ("walk", "bike", "car")


class CourierType(Base):
    __tablename__ = "courier_types"
    __table_args__ = (
        CheckConstraint(in_list_sql("type", COURIER_TYPES), name="type_valid"),
        CheckConstraint(
            "speed_kmh > 0 AND max_parcel_weight_kg > 0 AND max_parcel_length_cm > 0"
            " AND max_parcel_width_cm > 0 AND max_parcel_height_cm > 0"
            " AND trip_max_weight_kg > 0 AND trip_max_volume_l > 0 AND max_leg_minutes > 0"
            " AND load_minutes > 0 AND service_minutes > 0",
            name="params_positive",
        ),
        CheckConstraint("detour_factor >= 1.0 AND detour_factor <= 3.0", name="detour_range"),
        CheckConstraint("cost_per_courier >= 0 AND cost_per_hour >= 0", name="costs_non_negative"),
    )

    type: Mapped[str] = mapped_column(String(10), primary_key=True)
    speed_kmh: Mapped[float] = mapped_column(Float)
    max_parcel_weight_kg: Mapped[float] = mapped_column(Float)
    max_parcel_length_cm: Mapped[float] = mapped_column(Float)
    max_parcel_width_cm: Mapped[float] = mapped_column(Float)
    max_parcel_height_cm: Mapped[float] = mapped_column(Float)
    trip_max_weight_kg: Mapped[float] = mapped_column(Float)
    trip_max_volume_l: Mapped[float] = mapped_column(Float)
    max_leg_minutes: Mapped[int] = mapped_column(Integer)
    load_minutes: Mapped[int] = mapped_column(Integer)
    service_minutes: Mapped[int] = mapped_column(Integer)
    detour_factor: Mapped[float] = mapped_column(Float)
    cost_per_courier: Mapped[float] = mapped_column(Numeric(10, 2, asdecimal=False))
    cost_per_hour: Mapped[float] = mapped_column(Numeric(10, 2, asdecimal=False))
