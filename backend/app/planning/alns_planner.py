import logging
import math
import time
from collections import defaultdict
from collections.abc import Sequence

import numpy as np

from app.config import get_settings
from app.domain.models import COURIER_KINDS_ASCENDING, CourierKind, Priority
from app.domain.summaries import count_by_kind, shortage_or_none
from app.planning.alns import model as alns_model
from app.planning.alns.solve import Solution, solve
from app.planning.interface import (
    PlannedRoute,
    PlannedStop,
    PlannedTrip,
    PlanningCourier,
    PlanningParcel,
    PlanningRequest,
    PlanResult,
    TypeParams,
    UnassignedParcel,
    UnassignedReason,
)
from app.planning.shortage import estimate_shortage
from app.planning.trips import point_of

logger = logging.getLogger(__name__)

ALGORITHM_NAME = "alns-v1"
PRIORITY_PI = {Priority.HIGH: 3, Priority.MEDIUM: 1}
EPS = 1e-9


def _type_spec(params: TypeParams) -> alns_model.CourierType:
    dims = tuple(
        sorted(
            (params.max_parcel_length_cm, params.max_parcel_width_cm, params.max_parcel_height_cm),
            reverse=True,
        )
    )
    return alns_model.CourierType(
        name=params.kind.value,
        max_parcel_kg=params.max_parcel_weight_kg,
        max_dims_cm=dims,
        max_trip_kg=params.trip_max_weight_kg,
        max_trip_l=params.trip_max_volume_l,
        max_leg_min=params.max_leg_minutes,
        load_min=params.load_minutes,
        service_min=params.service_minutes,
        fixed_fee=params.cost_per_courier,
        hour_fee=params.cost_per_hour,
    )


def build_problem(
    request: PlanningRequest, located: Sequence[PlanningParcel]
) -> alns_model.Problem:
    kinds = [k for k in COURIER_KINDS_ASCENDING if k in request.type_params]
    points = [request.depot, *(point_of(p) for p in located)]
    mats = {
        k.value: np.array(request.travel_time.matrix(k, points, points)).astype(np.float64)
        for k in kinds
    }
    available: dict[str, int] = defaultdict(int)
    for courier in request.couriers:
        available[courier.kind.value] += 1
    parcels = tuple(
        alns_model.Parcel(
            id=i,
            weight=p.weight_kg,
            dims=tuple(sorted((p.length_cm, p.width_cm, p.height_cm), reverse=True)),
            priority=PRIORITY_PI[p.priority],
        )
        for i, p in enumerate(located)
    )
    return alns_model.Problem(
        alns_model.Instance(parcels, dict(available)),
        mats,
        {k.value: _type_spec(request.type_params[k]) for k in kinds},
        [k.value for k in kinds],
        request.shift_minutes,
    )


def _round_minute(value: float) -> int:
    return math.floor(value + 0.5)


class AlnsPlanner:
    name = ALGORITHM_NAME

    def __init__(
        self,
        time_limit_s: float | None = None,
        time_limit_large_s: float | None = None,
        large_threshold: int | None = None,
        seed: int | None = None,
        max_iters: int | None = None,
    ) -> None:
        settings = get_settings()
        self.time_limit_s = settings.plan_time_limit_s if time_limit_s is None else time_limit_s
        self.time_limit_large_s = (
            settings.plan_time_limit_large_s if time_limit_large_s is None else time_limit_large_s
        )
        self.large_threshold = (
            settings.plan_large_threshold if large_threshold is None else large_threshold
        )
        self.seed = settings.plan_seed if seed is None else seed
        self.max_iters = max_iters

    def limit_for(self, parcels_count: int) -> float:
        large = parcels_count >= self.large_threshold
        return self.time_limit_large_s if large else self.time_limit_s

    def plan(self, request: PlanningRequest) -> PlanResult:
        parcels = sorted(request.parcels, key=lambda p: p.id)
        unassigned: list[UnassignedParcel] = [
            UnassignedParcel(p.id, UnassignedReason.ADDRESS_NOT_RECOGNIZED)
            for p in parcels
            if p.coordinate is None
        ]
        located = [p for p in parcels if p.coordinate is not None]
        kinds = [k for k in COURIER_KINDS_ASCENDING if k in request.type_params]
        if not located or not kinds:
            reason = UnassignedReason.TOO_BIG_FOR_ANY_TYPE
            unassigned += [UnassignedParcel(p.id, reason) for p in located]
            return self._result(request, [], unassigned, {}, None, None)

        matrices_started = time.perf_counter()
        problem = build_problem(request, located)
        matrices_seconds = time.perf_counter() - matrices_started
        solution = solve(
            problem,
            request.cost_weight,
            self.limit_for(len(request.parcels)),
            self.seed,
            max_iters=self.max_iters,
        )
        state = solution.result.state
        self._log_matrices(request, matrices_seconds)
        logger.info(
            "ALNS: посилок=%d, запусків=%d, ітерацій=%d, поза планом=%d, час=%.2f с",
            len(located),
            solution.runs,
            solution.result.iterations,
            solution.result.n_unplaced,
            solution.time_s,
        )

        routes = self._routes(request, located, solution)
        reasons = {
            located[i].id: UnassignedReason(reason) for i, reason in problem.excluded.items()
        }
        lost = [located[i] for i in sorted(state.unplaced)]
        unassigned += [UnassignedParcel(pid, reason) for pid, reason in reasons.items()]
        unassigned += [UnassignedParcel(p.id, UnassignedReason.NOT_ENOUGH_COURIERS) for p in lost]

        lost_by_kind: dict[CourierKind, list[PlanningParcel]] = defaultdict(list)
        for index in state.unplaced:
            smallest = problem.allowed[index][0]
            lost_by_kind[CourierKind(smallest)].append(located[index])
        shortage = estimate_shortage(request, lost_by_kind) if lost else {}

        placed_pi = sum(problem.pri[node] for node in state.where)
        reported_time = state.time * problem.total_pi / placed_pi if placed_pi else 0.0
        return self._result(request, routes, unassigned, shortage, state.cost, reported_time)

    @staticmethod
    def _log_matrices(request: PlanningRequest, seconds: float) -> None:
        provider = request.travel_time
        cached = getattr(provider, "from_cache", None)
        if cached is None:
            logger.info("Матриці часу: %.2f с", seconds)
            return
        computed = provider.computed
        source = "з кешу" if computed == 0 else "пораховано на місці"
        logger.info(
            "Матриці часу: %.2f с (%s; з кешу %d, пораховано %d)", seconds, source, cached, computed
        )

    def _routes(
        self, request: PlanningRequest, located: Sequence[PlanningParcel], solution: Solution
    ) -> list[PlannedRoute]:
        state = solution.result.state
        problem = state.p
        by_kind: dict[str, list[PlanningCourier]] = defaultdict(list)
        for courier in sorted(request.couriers, key=lambda c: c.id):
            by_kind[courier.kind.value].append(courier)
        taken: dict[str, int] = defaultdict(int)
        routes: list[PlannedRoute] = []
        for entry in state.to_plan():
            pool = by_kind[entry.kind]
            if taken[entry.kind] >= len(pool):
                raise RuntimeError(f"ALNS використав більше кур'єрів типу {entry.kind}, ніж є")
            courier = pool[taken[entry.kind]]
            taken[entry.kind] += 1
            routes.append(PlannedRoute(courier.id, self._trips(request, problem, located, entry)))
        routes.sort(key=lambda r: r.courier_id)
        return routes

    @staticmethod
    def _trips(
        request: PlanningRequest,
        problem: alns_model.Problem,
        located: Sequence[PlanningParcel],
        entry: alns_model.CourierPlan,
    ) -> tuple[PlannedTrip, ...]:
        trips: list[PlannedTrip] = []
        clock = 0.0
        for number, nodes in enumerate(entry.trips, start=1):
            duration, _ = alns_model.trip_timeline(problem, entry.kind, nodes, clock)
            start = request.shift_start_minute + clock
            clock += duration
            end = request.shift_start_minute + clock
            stops = tuple(
                PlannedStop(order, located[node - 1].id) for order, node in enumerate(nodes, 1)
            )
            trips.append(PlannedTrip(number, _round_minute(start), _round_minute(end), stops))
        return tuple(trips)

    def _result(
        self,
        request: PlanningRequest,
        routes: list[PlannedRoute],
        unassigned: list[UnassignedParcel],
        shortage: dict[CourierKind, int],
        cost: float | None,
        avg_time: float | None,
    ) -> PlanResult:
        kinds = {c.id: c.kind for c in request.couriers}
        return PlanResult(
            algorithm=self.name,
            routes=tuple(routes),
            unassigned=tuple(sorted(unassigned, key=lambda u: u.parcel_id)),
            couriers_used=count_by_kind(kinds[r.courier_id] for r in routes),
            available_count=len(request.couriers),
            total_trip_minutes=sum(t.duration_minutes for r in routes for t in r.trips),
            shortage=shortage_or_none(shortage),
            reported_cost=cost,
            reported_avg_delivery_minutes=avg_time,
        )
