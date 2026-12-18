import json
from collections.abc import Sequence
from pathlib import Path

import numpy as np
import pytest

from app.domain.models import Coordinate, CourierKind, Priority
from app.planning.alns.model import Bounds, check_plan
from app.planning.alns.solve import stage
from app.planning.alns_planner import build_problem
from app.planning.interface import PlanningCourier, PlanningParcel, PlanningRequest
from tests.planning.helpers import BIKE, CAR, DEPOT, WALK, default_params

GOLDEN = json.loads((Path(__file__).parent / "golden" / "alns_golden.json").read_text("utf-8"))
EARTH_RADIUS_KM = 6371.0088


class StraightLineTravelTime:

    def __init__(self, params: dict) -> None:
        self._params = params

    def matrix(
        self,
        kind: CourierKind,
        origins: Sequence[Coordinate],
        destinations: Sequence[Coordinate],
    ) -> list[list[float]]:
        p = np.radians(np.asarray([(c.lat, c.lng) for c in origins], dtype=float))
        lat, lng = p[:, 0][:, None], p[:, 1][:, None]
        dlat, dlng = lat - lat.T, lng - lng.T
        a = np.sin(dlat / 2) ** 2 + np.cos(lat) * np.cos(lat.T) * np.sin(dlng / 2) ** 2
        km = 2 * EARTH_RADIUS_KM * np.arcsin(np.sqrt(a))
        t = self._params[kind]
        m = km * t.detour_factor / t.speed_kmh * 60
        np.fill_diagonal(m, 0.0)
        return m.tolist()


def _request(case: dict) -> tuple[PlanningRequest, list[PlanningParcel]]:
    parcels = [
        PlanningParcel(
            f"{q['id']:04d}",
            Coordinate(q["lat"], q["lng"]),
            q["weight"],
            *q["dims"],
            Priority.HIGH if q["priority"] == 3 else Priority.MEDIUM,
        )
        for q in case["parcels"]
    ]
    couriers = []
    for kind, base in ((WALK, 1), (BIKE, 101), (CAR, 201)):
        couriers += [PlanningCourier(base + i, kind) for i in range(case["couriers"][kind.value])]
    params = default_params()
    request = PlanningRequest(
        parcels=parcels,
        couriers=couriers,
        type_params=params,
        depot=DEPOT,
        travel_time=StraightLineTravelTime(params),
    )
    return request, parcels


def _run_three_modes(name: str, iters: int, seed: int) -> dict:
    request, parcels = _request(GOLDEN["cases"][name])
    problem = build_problem(request, parcels)
    results = {}
    _, results["cost"] = stage(problem, "cost", 0.5, None, 1e9, seed, max_iters=iters)
    _, results["time"] = stage(problem, "time", 0.5, None, 1e9, seed, max_iters=iters)
    c, t = results["cost"], results["time"]
    bounds = Bounds(c.cost, t.cost, t.time, c.time)
    assert bounds.c_span > 0 and bounds.t_span > 0
    _, results["F"] = stage(problem, "F", 0.5, bounds, 1e9, seed, max_iters=iters)
    return results


def _assert_same(name: str, results: dict, expected: dict) -> None:
    for mode, result in results.items():
        want = expected[mode]
        assert result.cost == pytest.approx(want["C"], rel=1e-9), f"{name} {mode}: C"
        assert result.time == pytest.approx(want["T"], rel=1e-9), f"{name} {mode}: T"
        assert result.n_unplaced == want["unplaced"]
        plan = [[c.kind, c.trips] for c in result.state.to_plan()]
        assert plan == want["plan"], f"{name} {mode}: план відрізняється"


@pytest.mark.parametrize("name", ["50-0", "100-1"])
def test_alns_matches_reference_plans(name: str) -> None:
    results = _run_three_modes(name, GOLDEN["iterations"], GOLDEN["seed"])
    _assert_same(name, results, GOLDEN["cases"][name]["expected"])


@pytest.mark.parametrize("name", ["50-0", "100-1"])
def test_golden_plans_pass_check_plan(name: str) -> None:
    results = _run_three_modes(name, GOLDEN["iterations"], GOLDEN["seed"])
    for mode, result in results.items():
        problem = result.state.p
        assert check_plan(problem, result.state.to_plan()) == [], f"{name} {mode}"
