from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from enum import StrEnum
from typing import Protocol

from app.domain.models import (
    Coordinate,
    CourierKind,
    ParcelSize,
    Priority,
    TripCapacity,
    TypeLimits,
)
from app.planning.travel_time import HaversineTravelTime, TravelProfile, TravelTimeProvider

SHIFT_MINUTES = 540
SHIFT_START_MINUTE = 9 * 60


class UnassignedReason(StrEnum):
    ADDRESS_NOT_RECOGNIZED = "addressNotRecognized"
    TOO_BIG_FOR_ANY_TYPE = "tooBigForAnyType"
    UNREACHABLE = "unreachable"
    NOT_ENOUGH_COURIERS = "notEnoughCouriers"


@dataclass(frozen=True, slots=True)
class PlanningParcel:
    id: str
    coordinate: Coordinate | None
    weight_kg: float
    length_cm: float
    width_cm: float
    height_cm: float
    priority: Priority

    @property
    def size(self) -> ParcelSize:
        return ParcelSize(self.weight_kg, self.length_cm, self.width_cm, self.height_cm)


@dataclass(frozen=True, slots=True)
class PlanningCourier:
    id: int
    kind: CourierKind


@dataclass(frozen=True, slots=True)
class TypeParams:
    kind: CourierKind
    speed_kmh: float
    max_parcel_weight_kg: float
    max_parcel_length_cm: float
    max_parcel_width_cm: float
    max_parcel_height_cm: float
    trip_max_weight_kg: float
    trip_max_volume_l: float
    max_leg_minutes: float
    load_minutes: float
    service_minutes: float
    detour_factor: float
    cost_per_courier: float = 0.0
    cost_per_hour: float = 0.0

    @property
    def limits(self) -> TypeLimits:
        return TypeLimits(
            self.max_parcel_weight_kg,
            self.max_parcel_length_cm,
            self.max_parcel_width_cm,
            self.max_parcel_height_cm,
        )

    @property
    def capacity(self) -> TripCapacity:
        return TripCapacity(self.trip_max_weight_kg, self.trip_max_volume_l)


@dataclass(frozen=True, slots=True)
class PlanningRequest:
    parcels: Sequence[PlanningParcel]
    couriers: Sequence[PlanningCourier]
    type_params: Mapping[CourierKind, TypeParams]
    depot: Coordinate
    travel_time: TravelTimeProvider
    shift_minutes: int = SHIFT_MINUTES
    shift_start_minute: int = SHIFT_START_MINUTE
    cost_weight: float = 0.5
    time_weight: float = 0.5


@dataclass(frozen=True, slots=True)
class PlannedStop:
    order: int
    parcel_id: str


@dataclass(frozen=True, slots=True)
class PlannedTrip:
    number: int
    start_minute: int
    end_minute: int
    stops: tuple[PlannedStop, ...]

    @property
    def duration_minutes(self) -> int:
        return self.end_minute - self.start_minute


@dataclass(frozen=True, slots=True)
class PlannedRoute:
    courier_id: int
    trips: tuple[PlannedTrip, ...]


@dataclass(frozen=True, slots=True)
class UnassignedParcel:
    parcel_id: str
    reason: UnassignedReason


@dataclass(frozen=True, slots=True)
class PlanResult:
    algorithm: str
    routes: tuple[PlannedRoute, ...]
    unassigned: tuple[UnassignedParcel, ...]
    couriers_used: Mapping[CourierKind, int]
    available_count: int
    total_trip_minutes: int
    shortage: Mapping[CourierKind, int] | None
    reported_cost: float | None = None
    reported_avg_delivery_minutes: float | None = None


class Planner(Protocol):
    name: str

    def plan(self, request: PlanningRequest) -> PlanResult: ...


def haversine_provider(params: Mapping[CourierKind, TypeParams]) -> HaversineTravelTime:
    return HaversineTravelTime(
        {kind: TravelProfile(p.speed_kmh, p.detour_factor) for kind, p in params.items()}
    )
