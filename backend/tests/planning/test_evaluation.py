from collections.abc import Sequence

import pytest

from app.domain.models import Coordinate, CourierKind
from app.planning.evaluation import evaluate_plan
from app.planning.interface import (
    PlannedRoute,
    PlannedStop,
    PlannedTrip,
    PlanningCourier,
    PlanningParcel,
    PlanningRequest,
)
from tests.planning.helpers import BIKE, HIGH, MEDIUM, WALK, default_params


class LatitudeTravelTime:
    def matrix(
        self, kind: CourierKind, origins: Sequence[Coordinate], destinations: Sequence[Coordinate]
    ) -> list[list[float]]:
        return [[abs(a.lat - b.lat) * 100 for b in destinations] for a in origins]


def _parcel(parcel_id: str, lat: float, priority: object) -> PlanningParcel:
    return PlanningParcel(parcel_id, Coordinate(lat, 30.0), 1, 10, 10, 10, priority)


def _trip(number: int, start: int, end: int, *ids: str) -> PlannedTrip:
    stops = tuple(PlannedStop(order, pid) for order, pid in enumerate(ids, start=1))
    return PlannedTrip(number, start, end, stops)


def _request() -> PlanningRequest:
    return PlanningRequest(
        parcels=[
            _parcel("A", 0.10, MEDIUM),
            _parcel("B", 0.15, HIGH),
            _parcel("C", 0.20, MEDIUM),
            _parcel("D", 0.04, HIGH),
        ],
        couriers=[PlanningCourier(1, WALK), PlanningCourier(2, BIKE)],
        type_params=default_params(),
        depot=Coordinate(0.0, 30.0),
        travel_time=LatitudeTravelTime(),
    )


def test_cost_and_average_time_match_hand_calculation() -> None:
    routes = [
        PlannedRoute(1, (_trip(1, 540, 581, "A", "B"), _trip(2, 581, 629, "C"))),
        PlannedRoute(2, (_trip(1, 540, 559, "D"),)),
    ]
    metrics = evaluate_plan(_request(), routes)
    assert metrics.total_cost == pytest.approx(378 + 250 + 140 * 19 / 60)
    assert metrics.avg_delivery_minutes == pytest.approx(23.25)


def test_empty_plan_has_zero_metrics() -> None:
    metrics = evaluate_plan(_request(), [])
    assert (metrics.total_cost, metrics.avg_delivery_minutes) == (0.0, 0.0)


def test_high_priority_counts_three_times() -> None:
    request = _request()
    metrics = evaluate_plan(request, [PlannedRoute(1, (_trip(1, 540, 581, "A", "B"),))])
    assert metrics.avg_delivery_minutes == pytest.approx(21.0)
