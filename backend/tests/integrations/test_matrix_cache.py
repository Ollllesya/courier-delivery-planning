import dataclasses

import numpy as np
import pytest

from app.domain.models import Coordinate
from app.integrations.routing.matrix_cache import MatrixCache, points_digest
from app.integrations.routing.osm_graph import GraphBundle
from app.integrations.routing.osm_travel_time import OsmnxTravelTime
from tests.integrations.osm_helpers import A, B, C, D, tiny_bundle
from tests.planning.helpers import BIKE, CAR, WALK, default_params

POINTS = [A, B, C, D]
FAR = Coordinate(A.lat + 0.05, A.lng)


def provider(
    cache: MatrixCache | None,
    params: dict | None = None,
    bundle: GraphBundle | None = None,
    snap: float = 1000.0,
) -> OsmnxTravelTime:
    return OsmnxTravelTime(bundle or tiny_bundle(), params or default_params(), snap, cache)


def direct(o: list, d: list, kind=WALK, **kwargs) -> np.ndarray:
    return np.array(provider(None, **kwargs).matrix(kind, o, d))


def warmed(points: list, kind=WALK) -> tuple[MatrixCache, OsmnxTravelTime]:
    cache = MatrixCache(6)
    first = provider(cache)
    first.matrix(kind, points, points)
    assert (first.computed, first.from_cache) == (1, 0)
    return cache, first


@pytest.mark.parametrize("kind", [WALK, BIKE, CAR])
def test_cut_equals_direct_calculation_for_every_request_shape(kind) -> None:
    points = [A, B, C, D, FAR]
    cache, _ = warmed(points, kind)
    shuffled = [points[i] for i in (3, 0, 4, 2, 1)]
    cases = [
        (points, points),
        (shuffled, shuffled),
        ([A, C, FAR], [A, C, FAR]),
        ([A], [B, C, D]),
        ([B, C], [A]),
        ([A, B, C], [C, D]),
        ([FAR, A], [B, FAR]),
    ]
    for origins, destinations in cases:
        cached = provider(cache)
        got = np.array(cached.matrix(kind, origins, destinations))
        assert (cached.computed, cached.from_cache) == (0, 1), (origins, destinations)
        assert np.array_equal(got, direct(origins, destinations, kind))


def test_duplicated_far_point_is_cut_exactly_like_direct_calculation() -> None:
    cache, _ = warmed([A, B, FAR])
    points = [A, FAR, FAR, B]
    got = np.array(provider(cache).matrix(WALK, points, points))
    assert np.array_equal(got, direct(points, points))
    assert got[1][2] == pytest.approx(100.0)
    assert got[1][1] == 0.0


def test_square_result_is_stored_for_later_requests() -> None:
    cache = MatrixCache(6)
    first = provider(cache)
    first.matrix(WALK, POINTS, POINTS)
    assert len(cache) == 1
    second = provider(cache)
    second.matrix(WALK, POINTS[:3], POINTS[:3])
    assert (second.computed, second.from_cache) == (0, 1)


def test_non_square_request_is_computed_but_not_stored() -> None:
    cache = MatrixCache(6)
    p = provider(cache)
    p.matrix(WALK, [A], [B, C])
    assert (p.computed, len(cache)) == (1, 0)



def _misses(cache: MatrixCache, **kwargs) -> bool:
    other = provider(cache, **kwargs)
    other.matrix(WALK, POINTS, POINTS)
    return other.computed == 1 and other.from_cache == 0


def test_changed_address_is_a_cache_miss() -> None:
    cache, _ = warmed(POINTS)
    moved = [A, B, C, Coordinate(D.lat, D.lng + 0.0001)]
    other = provider(cache)
    other.matrix(WALK, moved, moved)
    assert (other.computed, other.from_cache) == (1, 0)


def test_changed_type_parameters_snap_limit_or_graph_are_cache_misses() -> None:
    cache, _ = warmed(POINTS)
    params = default_params()
    assert _misses(cache, params={**params, WALK: dataclasses.replace(params[WALK], speed_kmh=6)})
    assert _misses(
        cache, params={**params, WALK: dataclasses.replace(params[WALK], max_leg_minutes=30)}
    )
    assert _misses(cache, snap=500.0)
    new_graph = dataclasses.replace(tiny_bundle(), version="інша версія графа")
    assert _misses(cache, bundle=new_graph)


def test_another_kind_is_a_cache_miss() -> None:
    cache, _ = warmed(POINTS, WALK)
    other = provider(cache)
    other.matrix(BIKE, POINTS, POINTS)
    assert (other.computed, other.from_cache) == (1, 0)


def test_changed_depot_is_a_cache_miss() -> None:
    cache, _ = warmed(POINTS)
    new_depot = [Coordinate(A.lat + 0.0005, A.lng), B, C, D]
    other = provider(cache)
    other.matrix(WALK, new_depot, new_depot)
    assert other.computed == 1



def test_cache_keeps_at_most_capacity_entries_and_drops_the_oldest() -> None:
    cache = MatrixCache(2)
    p = provider(cache)
    sets = [[A, B], [A, C], [B, D]]
    for points in sets:
        p.matrix(WALK, points, points)
    assert len(cache) == 2
    assert (
        cache.cut(p.context(WALK), np.array([(A.lat, A.lng), (B.lat, B.lng)]), np.array([]), True)
        is None
    )
    survivor = provider(cache)
    survivor.matrix(WALK, [B, D], [B, D])
    assert survivor.from_cache == 1


def test_digest_ignores_order_repeats_and_rounding_beyond_six_digits() -> None:
    a = [(50.4501, 30.5234), (50.4, 30.5)]
    b = [(50.4, 30.5), (50.4501 + 1e-9, 30.5234), (50.4, 30.5)]
    assert points_digest(a) == points_digest(b)
    assert points_digest(a) != points_digest([(50.4501, 30.5234), (50.4, 30.5001)])
