from collections.abc import Sequence
from dataclasses import dataclass

from app.domain.models import Priority
from app.planning.interface import PlannedRoute, PlanningRequest

PRIORITY_WEIGHT = {Priority.MEDIUM: 1, Priority.HIGH: 3}
MINUTES_PER_HOUR = 60


@dataclass(frozen=True, slots=True)
class PlanMetrics:
    total_cost: float
    avg_delivery_minutes: float


def evaluate_plan(request: PlanningRequest, routes: Sequence[PlannedRoute]) -> PlanMetrics:
    kinds = {courier.id: courier.kind for courier in request.couriers}
    parcels = {parcel.id: parcel for parcel in request.parcels}
    total_cost = 0.0
    weighted_arrivals = 0.0
    weights = 0
    for route in routes:
        if not route.trips:
            continue
        kind = kinds[route.courier_id]
        params = request.type_params[kind]
        hours_minutes = route.trips[-1].end_minute - route.trips[0].start_minute
        total_cost += (
            params.cost_per_courier + params.cost_per_hour * hours_minutes / MINUTES_PER_HOUR
        )
        for trip in route.trips:
            stops = [parcels[stop.parcel_id] for stop in trip.stops]
            nodes = [request.depot, *(p.coordinate for p in stops)]
            matrix = request.travel_time.matrix(kind, nodes, nodes)
            clock = trip.start_minute + params.load_minutes
            for index, parcel in enumerate(stops, start=1):
                clock += matrix[index - 1][index]
                weight = PRIORITY_WEIGHT[parcel.priority]
                weighted_arrivals += weight * (clock - request.shift_start_minute)
                weights += weight
                clock += params.service_minutes
    average = weighted_arrivals / weights if weights else 0.0
    return PlanMetrics(total_cost=total_cost, avg_delivery_minutes=average)
