from dataclasses import dataclass
from enum import StrEnum

LITERS_PER_CUBIC_CM = 1 / 1000


class CourierKind(StrEnum):
    WALK = "walk"
    BIKE = "bike"
    CAR = "car"


COURIER_KINDS_ASCENDING: tuple[CourierKind, ...] = tuple(CourierKind)


class Priority(StrEnum):
    MEDIUM = "medium"
    HIGH = "high"


class ParcelStatus(StrEnum):
    NEW = "new"
    ASSIGNED = "assigned"
    DELIVERED = "delivered"
    FAILED = "failed"


@dataclass(frozen=True, slots=True)
class Coordinate:
    lat: float
    lng: float


@dataclass(frozen=True, slots=True)
class ParcelSize:
    weight_kg: float
    length_cm: float
    width_cm: float
    height_cm: float

    @property
    def volume_l(self) -> float:
        return self.length_cm * self.width_cm * self.height_cm * LITERS_PER_CUBIC_CM


@dataclass(frozen=True, slots=True)
class TypeLimits:
    max_parcel_weight_kg: float
    max_parcel_length_cm: float
    max_parcel_width_cm: float
    max_parcel_height_cm: float


@dataclass(frozen=True, slots=True)
class TripCapacity:
    max_weight_kg: float
    max_volume_l: float


@dataclass(frozen=True, slots=True)
class ParcelBrief:
    status: ParcelStatus
    priority: Priority
