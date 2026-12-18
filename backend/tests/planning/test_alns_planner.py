import dataclasses
import random

import pytest

from app.planning.alns.model import CourierPlan, trip_timeline
from app.planning.alns.solve import solve
from app.planning.alns_planner import AlnsPlanner, _round_minute, build_problem
from app.planning.evaluation import evaluate_plan
from app.planning.feasibility import size_fits
from app.planning.interface import PlanResult, UnassignedReason
from tests.planning.helpers import (
    BIKE,
    CAR,
    DEPOT,
    HIGH,
    MEDIUM,
    WALK,
    assigned_ids,
    couriers,
    default_params,
    kind_of,
    leg_minutes,
    parcel,
    reasons,
    request,
)

SHIFT = 540
SHIFT_START = 9 * 60
PLANNER = AlnsPlanner(time_limit_s=0.4, time_limit_large_s=0.4, large_threshold=500, seed=1)


def random_parcels(count: int, seed: int, radius_km: float = 6.0) -> list:
    rng = random.Random(seed)
    return [
        parcel(
            f"{20000 + i}",
            north_km=rng.uniform(-radius_km, radius_km),
            east_km=rng.uniform(-radius_km, radius_km),
            weight=round(rng.uniform(0.2, 12), 2),
            dims=(rng.randint(5, 70), rng.randint(5, 50), rng.randint(5, 40)),
            priority=HIGH if rng.random() < 0.1 else MEDIUM,
        )
        for i in range(count)
    ]


def check_all_constraints(result: PlanResult, parcels: list, available: list) -> None:
    params = default_params()
    by_id = {p.id: p for p in parcels}
    planned = [s.parcel_id for r in result.routes for t in r.trips for s in t.stops]
    unassigned = [u.parcel_id for u in result.unassigned]
    assert len(planned) == len(set(planned)), "посилка в плані двічі"
    assert sorted(planned + unassigned) == sorted(by_id), (
        "кожна посилка — або в плані, або з причиною"
    )
    assert len({r.courier_id for r in result.routes}) == len(result.routes)
    assert {r.courier_id for r in result.routes} <= {c.id for c in available}
    for route in result.routes:
        kind = kind_of(route.courier_id)
        p = params[kind]
        clock = SHIFT_START
        for number, trip in enumerate(route.trips, start=1):
            assert trip.number == number
            assert trip.start_minute == clock, "рейси йдуть один за одним від 9:00"
            assert trip.end_minute > trip.start_minute
            clock = trip.end_minute
            members = [by_id[s.parcel_id] for s in trip.stops]
            assert members, "порожній рейс"
            assert [s.order for s in trip.stops] == list(range(1, len(members) + 1))
            assert sum(m.weight_kg for m in members) <= p.trip_max_weight_kg
            assert sum(m.size.volume_l for m in members) <= p.trip_max_volume_l
            assert all(size_fits(m, p) for m in members)
            nodes = [DEPOT, *(m.coordinate for m in members), DEPOT]
            legs = [leg_minutes(kind, a, b, p) for a, b in zip(nodes, nodes[1:], strict=False)]
            assert all(leg <= p.max_leg_minutes + 1e-9 for leg in legs), "перехід довший за ліміт"
        assert clock <= SHIFT_START + SHIFT, "зміна довша за 540 хв"
    for kind in (WALK, BIKE, CAR):
        used = sum(1 for r in result.routes if kind_of(r.courier_id) is kind)
        assert used <= sum(1 for c in available if c.kind is kind)


def test_plan_respects_all_constraints_on_a_random_scenario() -> None:
    parcels = random_parcels(60, seed=5)
    team = couriers(3, 4, 5)
    result = PLANNER.plan(request(parcels, team))
    assert result.algorithm == "alns-v1"
    assert result.available_count == 12
    check_all_constraints(result, parcels, team)
    assert sum(result.couriers_used.values()) == len(result.routes)


def test_constraints_hold_under_shortage_as_well() -> None:
    parcels = random_parcels(40, seed=9)
    team = couriers(walk=1)
    result = PLANNER.plan(request(parcels, team))
    check_all_constraints(result, parcels, team)
    assert any(u.reason is UnassignedReason.NOT_ENOUGH_COURIERS for u in result.unassigned)
    assert result.shortage is not None


def test_total_trip_minutes_is_the_sum_of_trip_durations() -> None:
    parcels = random_parcels(30, seed=2)
    result = PLANNER.plan(request(parcels, couriers(2, 2, 3)))
    expected = sum(t.end_minute - t.start_minute for r in result.routes for t in r.trips)
    assert result.total_trip_minutes == expected > 0


def test_every_parcel_is_planned_when_couriers_are_plentiful() -> None:
    parcels = random_parcels(25, seed=4, radius_km=3.0)
    result = PLANNER.plan(request(parcels, couriers(5, 5, 5)))
    assert assigned_ids(result) == {p.id for p in parcels}
    assert not result.unassigned
    assert result.shortage is None



def test_parcel_without_coordinates_is_address_not_recognized() -> None:
    parcels = [parcel("1"), parcel("2", located=False)]
    result = PLANNER.plan(request(parcels, couriers(car=1)))
    assert reasons(result) == {"2": "addressNotRecognized"}
    assert assigned_ids(result) == {"1"}


def test_too_big_parcel_is_too_big_for_any_type() -> None:
    result = PLANNER.plan(request([parcel("1", weight=80.0), parcel("2")], couriers(car=1)))
    assert reasons(result) == {"1": "tooBigForAnyType"}


def test_far_parcel_that_fits_by_size_is_unreachable() -> None:
    result = PLANNER.plan(request([parcel("1", north_km=80.0), parcel("2")], couriers(1, 1, 1)))
    assert reasons(result) == {"1": "unreachable"}


def test_parcel_for_missing_courier_type_is_not_enough_couriers_and_shortage_by_type() -> None:
    parcels = [parcel(str(i), north_km=1.0 + i, weight=20.0) for i in range(3)]
    result = PLANNER.plan(request(parcels, couriers(walk=2)))
    assert set(reasons(result).values()) == {"notEnoughCouriers"}
    assert len(reasons(result)) == 3
    assert result.routes == ()
    assert result.shortage is not None
    assert result.shortage[CAR] >= 1
    assert result.shortage[WALK] == 0


def test_empty_inputs() -> None:
    assert PLANNER.plan(request([], couriers(car=1))).routes == ()
    result = PLANNER.plan(request([parcel("1")], []))
    assert result.routes == ()
    assert reasons(result) == {"1": "notEnoughCouriers"}
    assert result.available_count == 0



def _problem(parcels: list, team: list):
    req = request(parcels, team)
    return build_problem(req, parcels)


def test_alpha_one_and_zero_make_a_single_run() -> None:
    problem = _problem(random_parcels(20, seed=1), couriers(2, 2, 2))
    for alpha in (0, 1):
        solution = solve(problem, alpha, 1.0, seed=1, max_iters=5)
        assert solution.runs == 1
        assert solution.bounds is None
        assert len(solution.stages) == 1


def test_intermediate_alpha_makes_three_runs_with_bounds_from_first_two() -> None:
    problem = _problem(random_parcels(40, seed=5), couriers(3, 4, 5))
    solution = solve(problem, 0.5, 5.0, seed=1, max_iters=20)
    first, second, main = solution.stages
    assert solution.runs == 3
    assert solution.result is main
    b = solution.bounds
    assert b is not None
    assert (b.c_min, b.t_max) == (first.cost, first.time)
    assert (b.c_max, b.t_min) == (second.cost, second.time)


def test_equal_bounds_give_the_plan_of_the_first_run() -> None:
    problem = _problem([parcel("1", north_km=2.0)], couriers(car=1))
    solution = solve(problem, 0.5, 1.0, seed=1, max_iters=3)
    assert solution.runs == 2
    assert solution.result is solution.stages[0]


def test_time_limit_depends_on_parcel_count() -> None:
    planner = AlnsPlanner(time_limit_s=3, time_limit_large_s=5, large_threshold=500, seed=0)
    assert planner.limit_for(499) == 3
    assert planner.limit_for(500) == 5
    assert planner.limit_for(1200) == 5


def test_cost_weight_is_passed_to_the_search(monkeypatch: pytest.MonkeyPatch) -> None:
    seen: list[float] = []
    import app.planning.alns_planner as module

    real = module.solve

    def spy(problem, alpha, *args, **kwargs):
        seen.append(alpha)
        return real(problem, alpha, *args, **kwargs)

    monkeypatch.setattr(module, "solve", spy)
    base = request([parcel("1"), parcel("2", north_km=2.0)], couriers(car=1))
    PLANNER.plan(dataclasses.replace(base, cost_weight=0.7, time_weight=0.3))
    assert seen == [0.7]



def test_minutes_are_rounded_from_the_accumulated_float_sum() -> None:
    parcels = [parcel("1", north_km=2.3, east_km=1.1)]
    req = request(parcels, couriers(car=1))
    problem = build_problem(req, parcels)
    entry = CourierPlan("car", [[1], [1]])
    trips = AlnsPlanner._trips(req, problem, parcels, entry)
    d, _ = trip_timeline(problem, "car", [1], 0.0)
    assert trips[0].start_minute == SHIFT_START
    assert trips[0].end_minute == _round_minute(SHIFT_START + d)
    assert trips[1].start_minute == trips[0].end_minute
    assert trips[1].end_minute == _round_minute(SHIFT_START + 2 * d)


@pytest.mark.parametrize(("value", "expected"), [(540.4, 540), (540.5, 541), (540.6, 541)])
def test_round_minute_is_to_nearest(value: float, expected: int) -> None:
    assert _round_minute(value) == expected


def test_last_trip_never_ends_after_the_shift() -> None:
    parcels = random_parcels(70, seed=11)
    result = PLANNER.plan(request(parcels, couriers(2, 3, 4)))
    assert result.routes
    assert all(r.trips[-1].end_minute <= SHIFT_START + SHIFT for r in result.routes)



def test_algorithm_metrics_agree_with_evaluate_plan_within_one_percent() -> None:
    parcels = random_parcels(60, seed=5)
    req = request(parcels, couriers(3, 4, 5))
    result = PLANNER.plan(req)
    metrics = evaluate_plan(req, result.routes)
    assert result.reported_cost == pytest.approx(metrics.total_cost, rel=0.01)
    assert result.reported_avg_delivery_minutes == pytest.approx(
        metrics.avg_delivery_minutes, rel=0.01
    )
