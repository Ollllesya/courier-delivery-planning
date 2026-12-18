import math
from collections.abc import Mapping, Sequence

from app.domain.models import Coordinate, CourierKind, Priority
from app.planning.interface import (
    PlanningCourier,
    PlanningParcel,
    PlanningRequest,
    PlanResult,
    TypeParams,
    haversine_provider,
)
from app.planning.travel_time import haversine_km

DEPOT = Coordinate(50.4501, 30.5234)
KM_PER_DEGREE_LAT = 111.195
KM_PER_DEGREE_LNG = KM_PER_DEGREE_LAT * math.cos(math.radians(DEPOT.lat))
WALK, BIKE, CAR = CourierKind.WALK, CourierKind.BIKE, CourierKind.CAR
HIGH, MEDIUM = Priority.HIGH, Priority.MEDIUM


def default_params() -> dict[CourierKind, TypeParams]:
    return {
        WALK: TypeParams(WALK, 5, 5, 40, 30, 30, 10, 40, 25, 5, 3, 1.20, 200, 120),
        BIKE: TypeParams(BIKE, 15, 10, 60, 40, 40, 20, 80, 25, 8, 3, 1.25, 250, 140),
        CAR: TypeParams(CAR, 25, 50, 120, 80, 60, 100, 400, 40, 15, 6, 1.40, 400, 200),
    }


def point(north_km: float, east_km: float = 0.0) -> Coordinate:
    return Coordinate(
        DEPOT.lat + north_km / KM_PER_DEGREE_LAT, DEPOT.lng + east_km / KM_PER_DEGREE_LNG
    )


def parcel(
    parcel_id: str,
    north_km: float = 1.0,
    east_km: float = 0.0,
    weight: float = 1.0,
    dims: tuple[float, float, float] = (10, 10, 10),
    priority: Priority = MEDIUM,
    located: bool = True,
) -> PlanningParcel:
    coordinate = point(north_km, east_km) if located else None
    return PlanningParcel(parcel_id, coordinate, weight, dims[0], dims[1], dims[2], priority)


def couriers(walk: int = 0, bike: int = 0, car: int = 0) -> list[PlanningCourier]:
    result = [PlanningCourier(1 + i, WALK) for i in range(walk)]
    result += [PlanningCourier(101 + i, BIKE) for i in range(bike)]
    result += [PlanningCourier(201 + i, CAR) for i in range(car)]
    return result


def request(
    parcels: Sequence[PlanningParcel],
    available: Sequence[PlanningCourier],
    params: Mapping[CourierKind, TypeParams] | None = None,
) -> PlanningRequest:
    type_params = dict(params) if params is not None else default_params()
    return PlanningRequest(
        parcels=parcels,
        couriers=available,
        type_params=type_params,
        depot=DEPOT,
        travel_time=haversine_provider(type_params),
    )


def kind_of(courier_id: int) -> CourierKind:
    return WALK if courier_id < 100 else BIKE if courier_id < 200 else CAR


def reasons(result: PlanResult) -> dict[str, str]:
    return {u.parcel_id: u.reason.value for u in result.unassigned}


def assigned_ids(result: PlanResult) -> set[str]:
    return {s.parcel_id for r in result.routes for t in r.trips for s in t.stops}


def leg_minutes(kind: CourierKind, a: Coordinate, b: Coordinate, params: TypeParams) -> float:
    return haversine_km(a, b) * params.detour_factor / params.speed_kmh * 60
