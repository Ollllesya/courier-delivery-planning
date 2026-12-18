from collections.abc import Mapping, Sequence

from app.domain.models import CourierKind
from app.planning.interface import PlanningParcel, PlanningRequest
from app.planning.packing import pack_decreasing
from app.planning.trips import Trip, build_trips


def shifts_needed(trips: Sequence[Trip], shift_minutes: int) -> int:
    return len(pack_decreasing([t.duration for t in trips], shift_minutes)[0])


def estimate_shortage(
    request: PlanningRequest, lost: Mapping[CourierKind, Sequence[PlanningParcel]]
) -> dict[CourierKind, int]:
    result: dict[CourierKind, int] = {}
    for kind, parcels in lost.items():
        if not parcels or kind not in request.type_params:
            continue
        ordered = sorted(parcels, key=lambda p: p.id)
        trips = build_trips(
            kind,
            request.type_params[kind],
            ordered,
            request.depot,
            request.travel_time,
            request.shift_minutes,
        )
        result[kind] = shifts_needed(trips, request.shift_minutes)
    return result
