import dataclasses

import pytest

from app.domain.models import Coordinate
from app.integrations.routing.osm_travel_time import OsmnxTravelTime
from tests.integrations.osm_helpers import A, B, C, D, tiny_bundle
from tests.planning.helpers import BIKE, CAR, WALK, default_params

POINTS = [A, B, C, D]


def provider(params: dict | None = None, max_snap_m: float = 1000.0) -> OsmnxTravelTime:
    return OsmnxTravelTime(tiny_bundle(), params or default_params(), max_snap_m)


def minutes(meters: float, speed_kmh: float) -> float:
    return meters / (speed_kmh / 3.6) / 60


def test_walk_time_is_edge_length_divided_by_type_speed() -> None:
    m = provider().matrix(WALK, POINTS, POINTS)
    assert m[0][1] == pytest.approx(minutes(100, 5))
    assert m[0][2] == pytest.approx(minutes(300, 5))
    assert m[1][0] == pytest.approx(minutes(150, 5))
    assert m[0][1] != m[1][0]
    assert m[2][1] == pytest.approx(minutes(200, 5))


def test_diagonal_is_zero() -> None:
    m = provider().matrix(WALK, POINTS, POINTS)
    assert [m[i][i] for i in range(4)] == [0.0] * 4


def test_change_of_speed_changes_walk_and_bike_time_without_rebuilding_the_graph() -> None:
    params = default_params()
    fast = {**params, WALK: dataclasses.replace(params[WALK], speed_kmh=10)}
    slow = provider(params).matrix(WALK, POINTS, POINTS)[0][1]
    quick = provider(fast).matrix(WALK, POINTS, POINTS)[0][1]
    assert slow == pytest.approx(1.2)
    assert quick == pytest.approx(0.6)
    bike = provider(params).matrix(BIKE, POINTS, POINTS)[0][1]
    assert bike == pytest.approx(minutes(100, 15))


def test_car_time_comes_from_the_graph_in_seconds_not_from_speed() -> None:
    params = default_params()
    other = {**params, CAR: dataclasses.replace(params[CAR], speed_kmh=99)}
    m = provider(params).matrix(CAR, POINTS, POINTS)
    assert m[0][1] == pytest.approx(60 / 60)
    assert provider(other).matrix(CAR, POINTS, POINTS)[0][1] == pytest.approx(1.0)


def test_far_or_unreachable_transitions_become_four_times_the_leg_limit() -> None:
    m = provider().matrix(WALK, POINTS, POINTS)
    assert m[2][3] == pytest.approx(100)
    assert m[0][3] == pytest.approx(100)
    assert m[3][0] == pytest.approx(100)
    assert m[0][2] < 75


def test_limit_is_three_times_the_leg_limit_per_type() -> None:
    car = provider().matrix(CAR, POINTS, POINTS)
    assert car[2][3] == pytest.approx(70)
    assert car[0][3] == pytest.approx((100 + 200 + 7000) * 0.6 / 60)


def test_address_farther_than_one_km_from_the_graph_is_unreachable_both_ways() -> None:
    outside = Coordinate(A.lat + 0.05, A.lng)
    points = [A, B, outside]
    m = provider().matrix(WALK, points, points)
    assert m[0][2] == pytest.approx(100)
    assert m[2][0] == pytest.approx(100)
    assert m[2][1] == pytest.approx(100)
    assert m[2][2] == 0.0
    assert m[0][1] == pytest.approx(1.2)


def test_snap_limit_is_configurable() -> None:
    nearby = Coordinate(A.lat - 0.002, A.lng)
    points = [nearby, B]
    assert provider(max_snap_m=1000).matrix(WALK, points, points)[0][1] < 100
    assert provider(max_snap_m=100).matrix(WALK, points, points)[0][1] == pytest.approx(100)


def test_arbitrary_origin_and_destination_lists() -> None:
    m = provider().matrix(WALK, [A], [B, C])
    assert len(m) == 1
    assert m[0] == pytest.approx([minutes(100, 5), minutes(300, 5)])
    square = provider().matrix(WALK, POINTS, POINTS)
    block = provider().matrix(WALK, [C, A], [A, B])
    assert block[0] == pytest.approx([square[2][0], square[2][1]])
    assert block[1][0] == 0.0


def test_matrix_is_cached_within_one_provider_but_not_between_providers() -> None:
    one = provider()
    first = one.matrix(WALK, POINTS, POINTS)
    assert one.matrix(WALK, list(POINTS), list(POINTS)) is first
    assert one.matrix(BIKE, POINTS, POINTS) is not first
    assert provider().matrix(WALK, POINTS, POINTS) is not first
