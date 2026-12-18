from pydantic import Field

from app.domain.validation import MAX_COST
from app.schemas.auth import CourierKindName
from app.schemas.common import CamelModel


class CourierTypeOut(CamelModel):
    type: CourierKindName
    speed_kmh: float
    max_parcel_weight_kg: float
    max_parcel_length_cm: float
    max_parcel_width_cm: float
    max_parcel_height_cm: float
    trip_max_weight_kg: float
    trip_max_volume_l: float
    max_leg_minutes: int
    load_minutes: int
    service_minutes: int
    detour_factor: float
    cost_per_courier: float
    cost_per_hour: float


class CourierTypeUpdate(CamelModel):
    speed_kmh: float | None = Field(default=None, gt=0, le=200)
    max_parcel_weight_kg: float | None = Field(default=None, gt=0, le=1000)
    max_parcel_length_cm: float | None = Field(default=None, gt=0, le=1000)
    max_parcel_width_cm: float | None = Field(default=None, gt=0, le=1000)
    max_parcel_height_cm: float | None = Field(default=None, gt=0, le=1000)
    trip_max_weight_kg: float | None = Field(default=None, gt=0, le=10000)
    trip_max_volume_l: float | None = Field(default=None, gt=0, le=100000)
    max_leg_minutes: int | None = Field(default=None, gt=0, le=1440)
    load_minutes: int | None = Field(default=None, gt=0, le=1440)
    service_minutes: int | None = Field(default=None, gt=0, le=1440)
    detour_factor: float | None = None
    cost_per_courier: float | None = Field(default=None, ge=0, le=MAX_COST)
    cost_per_hour: float | None = Field(default=None, ge=0, le=MAX_COST)
