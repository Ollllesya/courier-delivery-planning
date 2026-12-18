import types

import numpy as np
import pytest

from app.config import get_settings
from app.domain.models import Coordinate
from app.integrations.routing.osm_graph import GraphStore, reset_store
from app.integrations.routing.osm_path import simplify, thin, trip_path
from app.services import matrix_service, path_service
from app.services.path_service import PathCache, paths_for, reset_path_cache
from tests.integrations.osm_helpers import A, B, C, D, tiny_bundle, write_tiny_files
from tests.planning.helpers import CAR, WALK, default_params

KEEP_ALL = -1.0


def path(points: list[Coordinate], kind=WALK, **kwargs):
    return trip_path(tiny_bundle(), kind, default_params()[kind], points, **kwargs)


def as_tuples(result: list[Coordinate]) -> list[tuple[float, float]]:
    return [(round(p.lat, 6), round(p.lng, 6)) for p in result]


def test_path_follows_graph_vertices_between_the_stops() -> None:
    result = path([A, C, A], tolerance_m=KEEP_ALL)
    assert as_tuples(result) == as_tuples([A, B, C, B, A])


def test_first_and_last_points_are_at_the_depot_and_pass_every_stop() -> None:
    result = path([A, B, C, A], tolerance_m=KEEP_ALL)
    assert as_tuples(result)[0] == as_tuples([A])[0]
    assert as_tuples(result)[-1] == as_tuples([A])[0]
    assert as_tuples([B])[0] in as_tuples(result)
    assert as_tuples([C])[0] in as_tuples(result)


def test_collinear_intermediate_vertices_are_removed_by_simplification() -> None:
    assert as_tuples(path([A, C, A])) == as_tuples([A, C, A])


def test_stop_at_the_same_vertex_as_the_previous_point_adds_nothing() -> None:
    assert as_tuples(path([A, A, A])) == as_tuples([A])


def test_unreachable_leg_is_replaced_by_a_straight_segment() -> None:
    result = path([A, D, A])
    assert as_tuples(result) == as_tuples([A, D, A])


def test_point_outside_the_graph_gives_no_path() -> None:
    far = Coordinate(A.lat + 0.05, A.lng)
    assert path([A, far, A]) is None


def test_car_uses_its_own_graph_in_seconds() -> None:
    assert as_tuples(path([A, C, A], kind=CAR, tolerance_m=KEEP_ALL)) == as_tuples([A, B, C, B, A])


def test_at_most_max_points_are_returned_with_ends_kept() -> None:
    result = path([A, C, A], tolerance_m=KEEP_ALL, max_points=3)
    assert len(result) == 3
    assert as_tuples(result)[0] == as_tuples(result)[-1] == as_tuples([A])[0]



def _line(offset_m: float) -> np.ndarray:
    lat = 50.45 + np.arange(5) * 0.001
    lng = np.full(5, 30.52)
    lng[2] += offset_m / (111_320 * np.cos(np.radians(50.45)))
    return np.column_stack([lat, lng])


def test_small_bend_is_dropped_and_large_bend_is_kept() -> None:
    assert len(simplify(_line(5.0), 10.0)) == 2
    kept = simplify(_line(15.0), 10.0)
    assert len(kept) == 3
    assert np.array_equal(kept[0], _line(15.0)[0]) and np.array_equal(kept[-1], _line(15.0)[-1])


def test_simplify_keeps_short_lines_and_closed_loops_are_not_collapsed() -> None:
    two = _line(0.0)[:2]
    assert np.array_equal(simplify(two, 10.0), two)
    loop = np.vstack([_line(60.0), _line(60.0)[::-1][1:]])
    assert len(simplify(loop, 10.0)) >= 3


def test_thin_keeps_ends_and_limits_the_count() -> None:
    points = np.column_stack([np.arange(1000.0), np.arange(1000.0)])
    thinned = thin(points, 100)
    assert len(thinned) <= 100
    assert np.array_equal(thinned[0], points[0]) and np.array_equal(thinned[-1], points[-1])
    assert thin(points[:50], 100) is not None and len(thin(points[:50], 100)) == 50



def trip(trip_id: int, parcels: list[str]) -> types.SimpleNamespace:
    stops = [types.SimpleNamespace(parcel_id=p) for p in parcels]
    return types.SimpleNamespace(id=trip_id, stops=stops)


@pytest.fixture
def osm_graph(tmp_path, monkeypatch: pytest.MonkeyPatch):
    write_tiny_files(tmp_path)
    store = GraphStore(tmp_path)
    reset_store(store)
    reset_path_cache(None)
    monkeypatch.setattr(get_settings(), "travel_time", "osm")
    scheduled: list[int] = []
    monkeypatch.setattr(matrix_service, "schedule_paths", scheduled.append)
    yield store, scheduled
    reset_store(None)
    reset_path_cache(None)


def test_paths_for_returns_none_and_schedules_when_not_ready(osm_graph) -> None:
    _, scheduled = osm_graph
    assert paths_for([trip(1, ["a", "b"])], plan_id=7) == {1: None}
    assert scheduled == [7]


def test_paths_for_returns_cached_geometry_without_scheduling(osm_graph) -> None:
    store, scheduled = osm_graph
    version = store.bundle().version
    t = trip(1, ["a", "b"])
    path_service.get_path_cache().put(path_service.path_key(t, version), [A, B])
    assert paths_for([t], plan_id=7) == {1: [A, B]}
    assert scheduled == []


def test_changed_stops_or_graph_version_miss_the_cache(osm_graph) -> None:
    store, _ = osm_graph
    version = store.bundle().version
    t = trip(1, ["a", "b"])
    path_service.get_path_cache().put(path_service.path_key(t, version), [A, B])
    assert paths_for([trip(1, ["a"])], 7) == {1: None}
    assert paths_for([trip(1, ["b", "a"])], 7) == {1: None}
    assert path_service.path_key(t, "інша версія") != path_service.path_key(t, version)


def test_no_paths_without_graph_or_with_haversine(
    tmp_path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(get_settings(), "travel_time", "osm")
    scheduled: list[int] = []
    monkeypatch.setattr(matrix_service, "schedule_paths", scheduled.append)
    reset_store(GraphStore(tmp_path / "немає"))
    try:
        assert paths_for([trip(1, ["a"])], 7) == {1: None}
        monkeypatch.setattr(get_settings(), "travel_time", "haversine")
        assert paths_for([trip(1, ["a"])], 7) == {1: None}
    finally:
        reset_store(None)
    assert scheduled == []


def test_path_cache_is_limited_in_size() -> None:
    cache = PathCache(capacity=2)
    for i in range(3):
        cache.put((i, "v", ()), [A])
    assert len(cache) == 2
    assert cache.get((0, "v", ())) is None and cache.get((2, "v", ())) == [A]
