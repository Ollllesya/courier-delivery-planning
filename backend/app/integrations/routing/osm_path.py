import math
import time
from collections.abc import Sequence
from typing import Any

import numpy as np
from scipy.sparse.csgraph import dijkstra

from app.domain.models import Coordinate, CourierKind
from app.integrations.routing.osm_graph import GraphBundle, haversine_m
from app.integrations.routing.osm_travel_time import DEFAULT_MAX_SNAP_M, LIMIT_FACTOR
from app.planning.interface import TypeParams

METERS_PER_DEGREE = 111_320.0
DEFAULT_TOLERANCE_M = 10.0
DEFAULT_MAX_POINTS = 500
COORDINATE_DIGITS = 6


def simplify(points: np.ndarray, tolerance_m: float) -> np.ndarray:
    n = len(points)
    if n <= 2:
        return points
    lat0 = float(points[:, 0].mean())
    xy = np.column_stack(
        [
            (points[:, 1] - points[0, 1]) * math.cos(math.radians(lat0)) * METERS_PER_DEGREE,
            (points[:, 0] - points[0, 0]) * METERS_PER_DEGREE,
        ]
    )
    keep = np.zeros(n, dtype=bool)
    keep[0] = keep[-1] = True
    stack = [(0, n - 1)]
    while stack:
        start, end = stack.pop()
        if end - start < 2:
            continue
        a, b = xy[start], xy[end]
        segment = b - a
        length = float(np.hypot(*segment))
        middle = xy[start + 1 : end]
        if length == 0.0:
            distances = np.hypot(*(middle - a).T)
        else:
            distances = np.abs(
                segment[0] * (middle[:, 1] - a[1]) - segment[1] * (middle[:, 0] - a[0])
            )
            distances = distances / length
        far = int(np.argmax(distances))
        if distances[far] > tolerance_m:
            index = start + 1 + far
            keep[index] = True
            stack.extend([(start, index), (index, end)])
    return points[keep]


def thin(points: np.ndarray, max_points: int) -> np.ndarray:
    if len(points) <= max_points:
        return points
    index = np.unique(np.round(np.linspace(0, len(points) - 1, max_points)).astype(int))
    result: np.ndarray = points[index]
    return result


def trip_path(
    bundle: GraphBundle,
    kind: CourierKind,
    params: TypeParams,
    points: Sequence[Coordinate],
    max_snap_m: float = DEFAULT_MAX_SNAP_M,
    tolerance_m: float = DEFAULT_TOLERANCE_M,
    max_points: int = DEFAULT_MAX_POINTS,
    pause_s: float = 0.0,
) -> list[Coordinate] | None:
    graph = bundle.graphs[kind.value]
    coords = np.array([(p.lat, p.lng) for p in points], dtype=float)
    _, nodes = graph.tree.query(np.column_stack([coords[:, 1] * graph.lng_scale, coords[:, 0]]))
    for point, node in zip(coords, nodes, strict=True):
        if haversine_m(point[0], point[1], graph.lat[node], graph.lng[node]) > max_snap_m:
            return None
    per_unit_s = 3.6 / params.speed_kmh if graph.unit == "m" else 1.0
    limit = LIMIT_FACTOR * params.max_leg_minutes * 60 / per_unit_s
    vertices = np.column_stack([graph.lat, graph.lng])
    pieces: list[np.ndarray] = []
    for source, target in zip(nodes[:-1], nodes[1:], strict=True):
        leg = _leg(graph.csr, vertices, int(source), int(target), limit)
        pieces.append(simplify(leg, tolerance_m))
        if pause_s:
            time.sleep(pause_s)
    path = pieces[0]
    for piece in pieces[1:]:
        path = np.vstack([path, piece[1:] if np.array_equal(path[-1], piece[0]) else piece])
    path = thin(path, max_points)
    return [
        Coordinate(round(float(lat), COORDINATE_DIGITS), round(float(lng), COORDINATE_DIGITS))
        for lat, lng in path
    ]


def _leg(csr: Any, vertices: np.ndarray, source: int, target: int, limit: float) -> np.ndarray:
    if source == target:
        return vertices[[source]]
    _, predecessors = dijkstra(
        csr, directed=True, indices=source, limit=limit, return_predecessors=True
    )
    chain = [target]
    while chain[-1] != source:
        previous = int(predecessors[chain[-1]])
        if previous < 0:
            return vertices[[source, target]]
        chain.append(previous)
    return vertices[chain[::-1]]
