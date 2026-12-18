from collections.abc import Sequence
from dataclasses import dataclass

from app.domain.models import Coordinate, CourierKind, Priority
from app.planning.feasibility import ceil_minutes
from app.planning.interface import PlanningParcel, TypeParams
from app.planning.travel_time import TravelTimeProvider

PRIORITY_ORDER = (Priority.HIGH, Priority.MEDIUM)
DEPOT = 0


@dataclass(frozen=True, slots=True)
class Trip:
    kind: CourierKind
    priority: Priority
    parcel_ids: tuple[str, ...]
    duration: int


def point_of(parcel: PlanningParcel) -> Coordinate:
    if parcel.coordinate is None:
        raise ValueError(f"Посилка {parcel.id} без координат не може бути в рейсі")
    return parcel.coordinate


def trip_minutes(params: TypeParams, legs_minutes: float, stops: int) -> float:
    return params.load_minutes + legs_minutes + params.service_minutes * stops


def _farthest_from_depot(matrix: list[list[float]], pool: Sequence[int]) -> int:
    return max(pool, key=lambda i: (matrix[DEPOT][i], -i))


def _nearest(matrix: list[list[float]], last: int, pool: Sequence[int]) -> int:
    return min(pool, key=lambda i: (matrix[last][i], i))


def _grow_trip(
    start: int,
    pool: list[int],
    parcels: Sequence[PlanningParcel],
    matrix: list[list[float]],
    params: TypeParams,
    shift: int,
) -> tuple[list[int], float]:
    route = [start]
    weight = parcels[start - 1].weight_kg
    volume = parcels[start - 1].size.volume_l
    legs = matrix[DEPOT][start]
    while pool:
        last = route[-1]
        candidate = _nearest(matrix, last, pool)
        parcel = parcels[candidate - 1]
        step = matrix[last][candidate]
        total = trip_minutes(params, legs + step + matrix[candidate][DEPOT], len(route) + 1)
        fits = (
            weight + parcel.weight_kg <= params.trip_max_weight_kg
            and volume + parcel.size.volume_l <= params.trip_max_volume_l
            and step <= params.max_leg_minutes
            and ceil_minutes(total) <= shift
        )
        if not fits:
            break
        route.append(candidate)
        pool.remove(candidate)
        weight += parcel.weight_kg
        volume += parcel.size.volume_l
        legs += step
    return route, legs + matrix[route[-1]][DEPOT]


def build_trips(
    kind: CourierKind,
    params: TypeParams,
    parcels: Sequence[PlanningParcel],
    depot: Coordinate,
    provider: TravelTimeProvider,
    shift: int,
) -> list[Trip]:
    if not parcels:
        return []
    nodes = [depot, *(point_of(p) for p in parcels)]
    matrix = provider.matrix(kind, nodes, nodes)
    trips: list[Trip] = []
    for priority in PRIORITY_ORDER:
        pool = [i for i, p in enumerate(parcels, start=1) if p.priority is priority]
        while pool:
            start = _farthest_from_depot(matrix, pool)
            pool.remove(start)
            route, legs = _grow_trip(start, pool, parcels, matrix, params, shift)
            duration = ceil_minutes(trip_minutes(params, legs, len(route)))
            ids = tuple(parcels[i - 1].id for i in route)
            trips.append(Trip(kind, priority, ids, duration))
    return trips
