import math

from app.domain.compatibility import fits_trip_capacity, fits_type
from app.planning.interface import PlanningParcel, TypeParams

ROUNDING_DIGITS = 6


def ceil_minutes(value: float) -> int:
    return math.ceil(round(value, ROUNDING_DIGITS))


def size_fits(parcel: PlanningParcel, params: TypeParams) -> bool:
    return fits_type(parcel.size, params.limits) and fits_trip_capacity(
        parcel.size, params.capacity
    )
