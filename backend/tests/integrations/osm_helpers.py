from pathlib import Path

import numpy as np
from scipy.sparse import csr_matrix

from app.domain.models import Coordinate
from app.integrations.routing.osm_graph import (
    GraphBundle,
    GraphMeta,
    RoadGraph,
    write_graph_file,
)

CENTER = (50.4501, 30.5234)
STEP = 0.001

EDGES = [(0, 1, 100.0), (1, 0, 150.0), (1, 2, 200.0), (2, 1, 200.0), (2, 3, 7000.0)]
NODES = [Coordinate(CENTER[0] + i * STEP, CENTER[1]) for i in range(4)]
A, B, C, D = NODES


def tiny_graph(kind: str, unit: str, scale: float = 1.0) -> RoadGraph:
    rows, cols, vals = zip(*EDGES, strict=True)
    csr = csr_matrix((np.array(vals) * scale, (rows, cols)), shape=(4, 4))
    lat = np.array([p.lat for p in NODES])
    lng = np.array([p.lng for p in NODES])
    return RoadGraph.build(kind, csr, lat, lng, unit, CENTER[0])


def tiny_bundle() -> GraphBundle:
    graphs = {
        "walk": tiny_graph("walk", "m"),
        "bike": tiny_graph("bike", "m"),
        "car": tiny_graph("car", "s", scale=0.6),
    }
    return GraphBundle(graphs, GraphMeta(CENTER[0], CENTER[1], 13_500, "2026-11-20"))


def write_tiny_files(directory: Path, center: tuple[float, float] = CENTER) -> None:
    import json

    directory.mkdir(parents=True, exist_ok=True)
    bundle = tiny_bundle()
    for kind, graph in bundle.graphs.items():
        write_graph_file(
            directory / f"graph_{kind}.npz", graph.unit, graph.csr, graph.lat, graph.lng
        )
    (directory / "meta.json").write_text(
        json.dumps(
            {
                "center_lat": center[0],
                "center_lng": center[1],
                "dist_m": 13500,
                "downloaded_at": "2026-11-20",
            }
        ),
        encoding="utf-8",
    )


def fake_fetch(kind: str, lat: float, lng: float, dist_m: float):
    graph = tiny_graph(kind, "s" if kind == "car" else "m")
    return graph.csr, graph.lat, graph.lng, graph.unit
