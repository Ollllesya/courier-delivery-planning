import time
from collections.abc import Mapping, Sequence

import numpy as np
from scipy.sparse.csgraph import dijkstra

from app.domain.models import Coordinate, CourierKind
from app.integrations.routing.matrix_cache import Context, MatrixCache
from app.integrations.routing.osm_graph import GraphBundle, RoadGraph, haversine_m
from app.planning.interface import TypeParams

UNREACHABLE_FACTOR = 4.0
LIMIT_FACTOR = 3.0
CHUNK = 2
DEFAULT_MAX_SNAP_M = 1_000.0


class OsmnxTravelTime:

    def __init__(
        self,
        bundle: GraphBundle,
        params: Mapping[CourierKind, TypeParams],
        max_snap_m: float = DEFAULT_MAX_SNAP_M,
        cache: MatrixCache | None = None,
        chunk: int = CHUNK,
        pause_s: float = 0.0,
    ) -> None:
        self._bundle = bundle
        self._params = params
        self._max_snap_m = max_snap_m
        self._shared = cache
        self._chunk = max(1, chunk)
        self._pause_s = pause_s
        self._cache: dict[tuple[str, bytes, bytes], list[list[float]]] = {}
        self.from_cache = 0
        self.computed = 0
        self.compute_seconds = 0.0

    def context(self, kind: CourierKind) -> Context:
        params = self._params[kind]
        return (
            kind.value,
            self._bundle.version,
            float(params.speed_kmh),
            float(params.max_leg_minutes),
            float(self._max_snap_m),
        )

    def matrix(
        self,
        kind: CourierKind,
        origins: Sequence[Coordinate],
        destinations: Sequence[Coordinate],
    ) -> list[list[float]]:
        o = _as_array(origins)
        d = o if destinations is origins else _as_array(destinations)
        key = (kind.value, o.tobytes(), d.tobytes())
        if key not in self._cache:
            same = o.shape == d.shape and np.array_equal(o, d)
            self._cache[key] = self._lookup_or_compute(kind, o, d, same)
        return self._cache[key]

    def _lookup_or_compute(
        self, kind: CourierKind, o: np.ndarray, d: np.ndarray, same: bool
    ) -> list[list[float]]:
        if self._shared is not None:
            cut = self._shared.cut(self.context(kind), o, d, same)
            if cut is not None:
                self.from_cache += 1
                return cut.tolist()
        started = time.perf_counter()
        m, far_src = self._compute(kind, o, d, same)
        self.compute_seconds += time.perf_counter() - started
        self.computed += 1
        if self._shared is not None and same:
            points = [(float(a), float(b)) for a, b in o]
            unreachable = float(UNREACHABLE_FACTOR * self._params[kind].max_leg_minutes)
            self._shared.put(self.context(kind), points, m, far_src, unreachable)
        return m.tolist()

    def _compute(
        self, kind: CourierKind, o: np.ndarray, d: np.ndarray, same: bool
    ) -> tuple[np.ndarray, np.ndarray]:
        params = self._params[kind]
        graph = self._bundle.graphs[kind.value]
        limit_min = params.max_leg_minutes
        per_unit_s = 3.6 / params.speed_kmh if graph.unit == "m" else 1.0
        limit = LIMIT_FACTOR * limit_min * 60 / per_unit_s
        points = o if same else np.vstack([o, d])
        nodes, near = self._snap(graph, points)
        src_nodes = nodes[: len(o)]
        dst_nodes = src_nodes if same else nodes[len(o) :]
        far = ~near
        far_src = far[: len(o)]
        far_dst = far_src if same else far[len(o) :]

        unique_src, back = np.unique(src_nodes, return_inverse=True)
        rows = np.empty((len(unique_src), len(dst_nodes)))
        for start in range(0, len(unique_src), self._chunk):
            chunk = unique_src[start : start + self._chunk]
            dist = dijkstra(graph.csr, directed=True, indices=chunk, limit=limit)
            rows[start : start + len(chunk)] = dist[:, dst_nodes]
            if self._pause_s:
                time.sleep(self._pause_s)
        m = rows[back] * per_unit_s / 60.0
        bad = float(UNREACHABLE_FACTOR * limit_min)
        m[~np.isfinite(m)] = bad
        m[m > LIMIT_FACTOR * limit_min] = bad
        m[far_src, :] = bad
        m[:, far_dst] = bad
        if same:
            np.fill_diagonal(m, 0.0)
        else:
            m[(o[:, None, :] == d[None, :, :]).all(axis=2)] = 0.0
        return m, far_src

    def _snap(self, graph: RoadGraph, points: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        _, nodes = graph.tree.query(np.column_stack([points[:, 1] * graph.lng_scale, points[:, 0]]))
        distances = np.array(
            [
                haversine_m(p[0], p[1], graph.lat[n], graph.lng[n])
                for p, n in zip(points, nodes, strict=True)
            ]
        )
        return nodes, distances <= self._max_snap_m


def _as_array(points: Sequence[Coordinate]) -> np.ndarray:
    return np.array([(p.lat, p.lng) for p in points], dtype=float).reshape(-1, 2)
