import json
import logging
import math
import threading
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import numpy as np
from scipy.sparse import csr_matrix
from scipy.spatial import cKDTree

from app.config import get_settings
from app.domain.errors import ConflictError

logger = logging.getLogger(__name__)

KINDS = ("walk", "bike", "car")
META_FILE = "meta.json"
GRAPH_DIST_M = 13_500
RELOAD_DISTANCE_M = 1_500
EARTH_RADIUS_M = 6_371_008.8
BACKEND_DIR = Path(__file__).resolve().parents[3]

READY, UPDATING, FAILED, MISSING = "ready", "updating", "failed", "missing"


@dataclass(frozen=True)
class RoadGraph:

    kind: str
    csr: csr_matrix
    lat: np.ndarray
    lng: np.ndarray
    unit: str
    tree: cKDTree
    lng_scale: float

    @classmethod
    def build(
        cls,
        kind: str,
        csr: csr_matrix,
        lat: np.ndarray,
        lng: np.ndarray,
        unit: str,
        center_lat: float,
    ) -> "RoadGraph":
        scale = math.cos(math.radians(center_lat))
        tree = cKDTree(np.column_stack([lng * scale, lat]))
        return cls(kind, csr, lat, lng, unit, tree, scale)


@dataclass(frozen=True)
class GraphMeta:
    center_lat: float
    center_lng: float
    dist_m: float
    downloaded_at: str


@dataclass(frozen=True)
class GraphBundle:
    graphs: dict[str, RoadGraph]
    meta: GraphMeta
    version: str = ""


def graph_dir() -> Path:
    path = Path(get_settings().osm_graph_dir)
    return path if path.is_absolute() else BACKEND_DIR / path


def haversine_m(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    p1, p2 = math.radians(lat1), math.radians(lat2)
    h = (
        math.sin((p2 - p1) / 2) ** 2
        + math.cos(p1) * math.cos(p2) * math.sin(math.radians(lng2 - lng1) / 2) ** 2
    )
    return 2 * EARTH_RADIUS_M * math.asin(math.sqrt(h))


def read_meta(directory: Path) -> GraphMeta:
    raw = json.loads((directory / META_FILE).read_text(encoding="utf-8"))
    return GraphMeta(
        float(raw["center_lat"]),
        float(raw["center_lng"]),
        float(raw["dist_m"]),
        str(raw.get("downloaded_at", "")),
    )


def write_graph_file(
    path: Path, kind_unit: str, csr: csr_matrix, lat: np.ndarray, lng: np.ndarray
) -> None:
    with path.open("wb") as handle:
        np.savez(
            handle,
            data=csr.data,
            indices=csr.indices,
            indptr=csr.indptr,
            shape=np.array(csr.shape),
            lat=lat,
            lng=lng,
            unit=np.array(kind_unit),
        )


def load_bundle(directory: Path) -> GraphBundle:
    meta = read_meta(directory)
    graphs: dict[str, RoadGraph] = {}
    for kind in KINDS:
        with np.load(directory / f"graph_{kind}.npz") as z:
            csr = csr_matrix((z["data"], z["indices"], z["indptr"]), shape=tuple(z["shape"]))
            graphs[kind] = RoadGraph.build(
                kind, csr, z["lat"], z["lng"], str(z["unit"]), meta.center_lat
            )
    files = [directory / f"graph_{kind}.npz" for kind in KINDS]
    stamp = max(path.stat().st_mtime_ns for path in files)
    version = f"{directory}|{meta.downloaded_at}|{meta.center_lat}|{meta.center_lng}|{stamp}"
    return GraphBundle(graphs, meta, version)


Fetcher = Callable[[str, float, float, float], tuple[csr_matrix, np.ndarray, np.ndarray, str]]


def fetch_graph(
    kind: str, lat: float, lng: float, dist_m: float
) -> tuple[csr_matrix, np.ndarray, np.ndarray, str]:
    import osmnx as ox

    network = {"walk": "walk", "bike": "bike", "car": "drive"}[kind]
    ox.settings.use_cache = False
    graph = ox.graph.graph_from_point((lat, lng), dist=dist_m, network_type=network)
    graph = ox.truncate.largest_component(graph, strongly=True)
    if kind == "car":
        graph = ox.routing.add_edge_speeds(graph)
        graph = ox.routing.add_edge_travel_times(graph)
        weight, unit = "travel_time", "s"
    else:
        weight, unit = "length", "m"
    digraph = ox.convert.to_digraph(graph, weight=weight)
    nodes = list(digraph.nodes)
    index = {v: i for i, v in enumerate(nodes)}
    rows, cols, vals = [], [], []
    for u, v, d in digraph.edges(data=True):
        rows.append(index[u])
        cols.append(index[v])
        vals.append(d[weight])
    csr = csr_matrix((vals, (rows, cols)), shape=(len(nodes), len(nodes)))
    lat_arr = np.array([digraph.nodes[v]["y"] for v in nodes])
    lng_arr = np.array([digraph.nodes[v]["x"] for v in nodes])
    return csr, lat_arr, lng_arr, unit


def download_graphs(
    lat: float,
    lng: float,
    dist_m: float = GRAPH_DIST_M,
    directory: Path | None = None,
    fetch: Fetcher = fetch_graph,
) -> GraphMeta:
    import tempfile

    target = directory or graph_dir()
    target.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".osm-", dir=target.parent) as tmp_name:
        tmp = Path(tmp_name)
        for kind in KINDS:
            csr, lat_arr, lng_arr, unit = fetch(kind, lat, lng, dist_m)
            write_graph_file(tmp / f"graph_{kind}.npz", unit, csr, lat_arr, lng_arr)
        meta = GraphMeta(lat, lng, dist_m, datetime.now(UTC).date().isoformat())
        (tmp / META_FILE).write_text(
            json.dumps(
                {
                    "center_lat": lat,
                    "center_lng": lng,
                    "dist_m": dist_m,
                    "downloaded_at": meta.downloaded_at,
                    "source": "OpenStreetMap через OSMnx",
                },
                ensure_ascii=False,
                indent=2,
            ),
            encoding="utf-8",
        )
        for name in [*(f"graph_{k}.npz" for k in KINDS), META_FILE]:
            (tmp / name).replace(target / name)
    return meta



class GraphStore:

    def __init__(self, directory: Path | None = None) -> None:
        self._directory = directory
        self._lock = threading.RLock()
        self._bundle: GraphBundle | None = None
        self._updating = False
        self._error: str | None = None
        self._thread: threading.Thread | None = None
        self.reload_listeners: list[Callable[[], None]] = []

    @property
    def directory(self) -> Path:
        return self._directory or graph_dir()

    def bundle(self) -> GraphBundle:
        with self._lock:
            if self._bundle is None:
                try:
                    self._bundle = load_bundle(self.directory)
                except (FileNotFoundError, KeyError, ValueError, OSError) as error:
                    raise ConflictError(
                        "Немає графа доріг: запустіть make osm-graph", code="osmGraphMissing"
                    ) from error
            return self._bundle

    def reload(self) -> None:
        with self._lock:
            self._bundle = load_bundle(self.directory)

    def meta(self) -> GraphMeta | None:
        try:
            return self.bundle().meta
        except ConflictError:
            return None

    def status(self) -> tuple[str, str | None]:
        with self._lock:
            if self._updating:
                return UPDATING, None
            if self._error is not None:
                return FAILED, self._error
        return (READY, None) if self.meta() is not None else (MISSING, None)

    def clear_error(self) -> None:
        with self._lock:
            self._error = None

    def is_far_from(self, lat: float, lng: float) -> bool:
        meta = self.meta()
        if meta is None:
            return True
        return haversine_m(lat, lng, meta.center_lat, meta.center_lng) > RELOAD_DISTANCE_M

    def require_ready(self, lat: float | None = None, lng: float | None = None) -> GraphBundle:
        state, _ = self.status()
        if state == UPDATING:
            raise ConflictError(
                "Оновлюється карта доріг для нового сортувального центру. "
                "Спробуйте за кілька хвилин",
                code="osmGraphUpdating",
            )
        if state == FAILED:
            raise ConflictError(OUTDATED_TEXT, code="osmGraphOutdated")
        bundle = self.bundle()
        if lat is not None and lng is not None and self.is_far_from(lat, lng):
            raise ConflictError(OUTDATED_TEXT, code="osmGraphOutdated")
        return bundle

    def start_update(
        self, lat: float, lng: float, fetch: Fetcher = fetch_graph, dist_m: float = GRAPH_DIST_M
    ) -> bool:
        with self._lock:
            if self._updating:
                return False
            self._updating = True
            self._error = None
            self._thread = threading.Thread(
                target=self._run_update, args=(lat, lng, dist_m, fetch), daemon=True
            )
            self._thread.start()
            return True

    def wait(self, timeout: float | None = None) -> None:
        thread = self._thread
        if thread is not None:
            thread.join(timeout)

    def _run_update(self, lat: float, lng: float, dist_m: float, fetch: Fetcher) -> None:
        try:
            download_graphs(lat, lng, dist_m, self.directory, fetch)
            bundle = load_bundle(self.directory)
        except Exception as error:
            logger.exception("Не вдалося оновити граф доріг")
            with self._lock:
                self._updating = False
                self._error = f"Не вдалося завантажити карту доріг ({type(error).__name__})"
            return
        with self._lock:
            self._bundle = bundle
            self._updating = False
            self._error = None
        logger.info("Граф доріг оновлено для центру %.5f, %.5f", lat, lng)
        for listener in list(self.reload_listeners):
            try:
                listener()
            except Exception:
                logger.exception("Обробник оновлення графа не вдався")


OUTDATED_TEXT = (
    "Не вдалося оновити карту доріг для сортувального центру. "
    "Перевірте інтернет і збережіть адресу центру ще раз"
)

_store: GraphStore | None = None
_store_lock = threading.Lock()


def get_store() -> GraphStore:
    global _store
    with _store_lock:
        if _store is None:
            _store = GraphStore()
        return _store


def reset_store(store: GraphStore | None = None) -> None:
    global _store
    with _store_lock:
        _store = store


def graph_info(store: GraphStore) -> dict[str, Any]:
    state, error = store.status()
    return {"status": state, "error": error}
