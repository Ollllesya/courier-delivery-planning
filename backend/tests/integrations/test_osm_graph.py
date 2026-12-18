import threading
from pathlib import Path

import pytest

from app.config import get_settings
from app.domain.errors import ConflictError
from app.integrations.routing import osm_graph
from app.integrations.routing.factory import get_travel_time
from app.integrations.routing.osm_graph import (
    GraphStore,
    download_graphs,
    load_bundle,
    read_meta,
    reset_store,
)
from app.integrations.routing.osm_travel_time import OsmnxTravelTime
from tests.integrations.osm_helpers import CENTER, fake_fetch, write_tiny_files
from tests.planning.helpers import default_params

KM = 1 / 111.195


@pytest.fixture(autouse=True)
def _clean_store() -> None:
    yield
    reset_store(None)


@pytest.fixture
def osm_mode(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(get_settings(), "travel_time", "osm")


def test_files_are_read_back_with_units_and_meta(tmp_path: Path) -> None:
    write_tiny_files(tmp_path)
    bundle = load_bundle(tmp_path)
    assert {k: g.unit for k, g in bundle.graphs.items()} == {"walk": "m", "bike": "m", "car": "s"}
    assert bundle.graphs["walk"].csr.shape == (4, 4)
    assert (bundle.meta.center_lat, bundle.meta.dist_m) == (CENTER[0], 13500)
    assert read_meta(tmp_path).downloaded_at == "2026-11-20"


def test_graph_is_read_from_disk_once_per_process(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    write_tiny_files(tmp_path)
    reads: list[Path] = []
    real = osm_graph.load_bundle

    def counting(directory: Path):
        reads.append(directory)
        return real(directory)

    monkeypatch.setattr(osm_graph, "load_bundle", counting)
    store = GraphStore(tmp_path)
    first = store.bundle()
    assert store.bundle() is first and store.bundle() is first
    assert len(reads) == 1


def test_missing_files_give_osm_graph_missing(tmp_path: Path) -> None:
    store = GraphStore(tmp_path / "немає")
    with pytest.raises(ConflictError) as error:
        store.bundle()
    assert error.value.code == "osmGraphMissing"
    assert error.value.message == "Немає графа доріг: запустіть make osm-graph"
    assert store.status() == ("missing", None)


def test_factory_returns_osm_provider_or_a_clear_error(tmp_path: Path, osm_mode: None) -> None:
    reset_store(GraphStore(tmp_path / "порожньо"))
    with pytest.raises(ConflictError) as error:
        get_travel_time(default_params())
    assert error.value.code == "osmGraphMissing"
    write_tiny_files(tmp_path / "є")
    reset_store(GraphStore(tmp_path / "є"))
    assert isinstance(get_travel_time(default_params()), OsmnxTravelTime)


def test_haversine_mode_does_not_need_graph_files(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(get_settings(), "travel_time", "haversine")
    reset_store(GraphStore(Path("/немає/такої/папки")))
    assert get_travel_time(default_params()) is not None



def test_updating_and_failed_states_block_plan_calculation(tmp_path: Path, osm_mode: None) -> None:
    write_tiny_files(tmp_path)
    store = GraphStore(tmp_path)
    reset_store(store)
    store._updating = True
    with pytest.raises(ConflictError) as updating:
        get_travel_time(default_params())
    assert updating.value.code == "osmGraphUpdating"
    assert "Оновлюється карта доріг" in updating.value.message
    store._updating, store._error = False, "Не вдалося завантажити карту доріг (OSError)"
    with pytest.raises(ConflictError) as failed:
        get_travel_time(default_params())
    assert failed.value.code == "osmGraphOutdated"
    assert "збережіть адресу центру ще раз" in failed.value.message


def test_depot_far_from_graph_center_is_outdated(tmp_path: Path) -> None:
    write_tiny_files(tmp_path)
    store = GraphStore(tmp_path)
    store.require_ready(CENTER[0], CENTER[1])
    with pytest.raises(ConflictError) as error:
        store.require_ready(CENTER[0] + 5 * KM, CENTER[1])
    assert error.value.code == "osmGraphOutdated"



@pytest.mark.parametrize(
    ("shift_km", "far"), [(0.0, False), (1.0, False), (1.49, False), (1.51, True), (10.0, True)]
)
def test_graph_is_reloaded_only_when_center_moves_more_than_1500_m(
    tmp_path: Path, shift_km: float, far: bool
) -> None:
    write_tiny_files(tmp_path)
    store = GraphStore(tmp_path)
    assert store.is_far_from(CENTER[0] + shift_km * KM, CENTER[1]) is far


def test_missing_graph_always_needs_loading(tmp_path: Path) -> None:
    assert GraphStore(tmp_path / "немає").is_far_from(*CENTER) is True



def test_download_writes_all_three_graphs_and_meta(tmp_path: Path) -> None:
    target = tmp_path / "osm"
    meta = download_graphs(50.0, 30.0, 13_500, target, fake_fetch)
    assert sorted(p.name for p in target.iterdir()) == [
        "graph_bike.npz",
        "graph_car.npz",
        "graph_walk.npz",
        "meta.json",
    ]
    assert (meta.center_lat, meta.center_lng) == (50.0, 30.0)
    assert load_bundle(target).meta.center_lat == 50.0
    assert [p.name for p in tmp_path.iterdir()] == ["osm"]


def test_failed_download_keeps_old_files_untouched(tmp_path: Path) -> None:
    write_tiny_files(tmp_path)
    before = {p.name: p.read_bytes() for p in tmp_path.iterdir()}

    def broken(kind: str, lat: float, lng: float, dist: float):
        if kind == "car":
            raise OSError("немає інтернету")
        return fake_fetch(kind, lat, lng, dist)

    with pytest.raises(OSError, match="немає інтернету"):
        download_graphs(51.0, 31.0, 13_500, tmp_path, broken)
    assert {p.name: p.read_bytes() for p in tmp_path.iterdir()} == before
    assert read_meta(tmp_path).center_lat == CENTER[0]



def test_background_update_switches_status_and_reloads_graph(tmp_path: Path) -> None:
    write_tiny_files(tmp_path)
    store = GraphStore(tmp_path)
    old = store.bundle()
    release = threading.Event()

    def slow(kind: str, lat: float, lng: float, dist: float):
        release.wait(5)
        return fake_fetch(kind, lat, lng, dist)

    assert store.start_update(50.0, 30.0, slow) is True
    assert store.status() == ("updating", None)
    assert store.start_update(50.0, 30.0, slow) is False
    assert store.bundle() is old
    release.set()
    store.wait(10)
    assert store.status() == ("ready", None)
    assert store.bundle() is not old
    assert store.bundle().meta.center_lat == 50.0


def test_failed_background_update_keeps_old_graph_and_can_be_restarted(tmp_path: Path) -> None:
    write_tiny_files(tmp_path)
    store = GraphStore(tmp_path)
    old = store.bundle()

    def offline(kind: str, lat: float, lng: float, dist: float):
        raise OSError("немає інтернету")

    store.start_update(50.0, 30.0, offline)
    store.wait(10)
    status, error = store.status()
    assert status == "failed"
    assert error and "Не вдалося завантажити карту доріг" in error
    assert store.bundle() is old
    assert store.start_update(50.0, 30.0, fake_fetch) is True
    store.wait(10)
    assert store.status() == ("ready", None)
