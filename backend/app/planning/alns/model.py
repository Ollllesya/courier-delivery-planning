
import itertools
import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field

import numpy as np

K_NEI = 20


@dataclass
class CourierPlan:
    kind: str
    trips: list[list[int]] = field(default_factory=list)


Plan = list[CourierPlan]


@dataclass(frozen=True)
class Bounds:

    c_min: float
    c_max: float
    t_min: float
    t_max: float

    @property
    def c_span(self) -> float:
        return self.c_max - self.c_min

    @property
    def t_span(self) -> float:
        return self.t_max - self.t_min


@dataclass(frozen=True)
class CourierType:

    name: str
    max_parcel_kg: float
    max_dims_cm: tuple[float, float, float]
    max_trip_kg: float
    max_trip_l: float
    max_leg_min: float
    load_min: float
    service_min: float
    fixed_fee: float
    hour_fee: float


@dataclass(frozen=True)
class Parcel:
    id: int
    weight: float
    dims: tuple[float, float, float]
    priority: int

    @property
    def volume(self) -> float:
        l, b, h = self.dims
        return l * b * h / 1000


@dataclass(frozen=True)
class Instance:
    parcels: tuple[Parcel, ...]
    couriers: Mapping[str, int]


class Problem:

    def __init__(
        self,
        instance: Instance,
        mats: Mapping[str, np.ndarray],
        types: Mapping[str, CourierType],
        kinds: Sequence[str],
        shift: float,
    ):
        self.instance = instance
        self.n = len(instance.parcels)
        self.kinds = tuple(kinds)
        self.types = dict(types)
        self.shift = shift
        self.mats: dict[str, np.ndarray] = dict(mats)
        self.ml = {k: m.tolist() for k, m in self.mats.items()}
        self.priority = np.array([0] + [p.priority for p in instance.parcels], dtype=float)
        self.pri = self.priority.tolist()
        self.wt = [0.0] + [p.weight for p in instance.parcels]
        self.vol = [0.0] + [p.volume for p in instance.parcels]
        self.allowed: list[tuple[str, ...]] = []
        self.excluded: dict[int, str] = {}
        for p in instance.parcels:
            ok, too_big = [], True
            node = p.id + 1
            for k in self.kinds:
                t = self.types[k]
                if (
                    p.weight > t.max_parcel_kg
                    or p.volume > t.max_trip_l
                    or any(d > m for d, m in zip(sorted(p.dims, reverse=True), t.max_dims_cm))
                ):
                    continue
                too_big = False
                m = self.ml[k]
                if m[0][node] <= t.max_leg_min and m[node][0] <= t.max_leg_min:
                    ok.append(k)
            self.allowed.append(tuple(ok))
            if not ok:
                self.excluded[p.id] = "tooBigForAnyType" if too_big else "unreachable"
        self.total_pi = float(
            sum(p.priority for p in instance.parcels if p.id not in self.excluded)
        )
        self._neighbors: dict[str, list[list[int]]] = {}

    @property
    def far_kind(self) -> str:
        return "car" if "car" in self.kinds else self.kinds[-1]

    def neighbors(self, kind: str) -> list[list[int]]:
        if kind not in self._neighbors:
            m = self.mats[kind][1:, 1:]
            sym = m + m.T
            np.fill_diagonal(sym, np.inf)
            order = np.argsort(sym, axis=1, kind="stable")[:, : self.n - 1]
            self._neighbors[kind] = (order + 1).tolist()
        return self._neighbors[kind]

    def knn(self, i: int) -> list[int]:
        if not self.allowed[i]:
            return []
        return self.neighbors(self.allowed[i][0])[i][:K_NEI]


def trip_timeline(problem: Problem, kind: str, nodes: list[int], start: float):
    t = problem.types[kind]
    m = problem.ml[kind]
    clock = start + t.load_min
    prev = 0
    arrivals = []
    for node in nodes:
        clock += m[prev][node]
        arrivals.append(clock)
        clock += t.service_min
        prev = node
    clock += m[prev][0]
    return clock - start, arrivals



def objective(c: float, t: float, alpha: float, b: Bounds) -> float:
    cs = b.c_span if b.c_span > 0 else 1.0
    ts = b.t_span if b.t_span > 0 else 1.0
    return alpha * (c - b.c_min) / cs + (1 - alpha) * (t - b.t_min) / ts


def check_plan(problem: Problem, plan: Plan, tol: float = 1e-9) -> list[str]:
    errors = []
    seen: set[int] = set()
    used = dict.fromkeys(problem.kinds, 0)
    for ci, c in enumerate(plan):
        t = problem.types[c.kind]
        m = problem.ml[c.kind]
        if c.trips:
            used[c.kind] += 1
        clock = 0.0
        for nodes in c.trips:
            parcels = [problem.instance.parcels[v - 1] for v in nodes]
            if not nodes:
                errors.append(f"кур'єр {ci}: порожній рейс")
            if sum(p.weight for p in parcels) > t.max_trip_kg + tol:
                errors.append(f"кур'єр {ci}: вага рейсу")
            if sum(p.volume for p in parcels) > t.max_trip_l + tol:
                errors.append(f"кур'єр {ci}: об'єм рейсу")
            legs = [0, *nodes, 0]
            if any(m[a][b] > t.max_leg_min + tol for a, b in itertools.pairwise(legs)):
                errors.append(f"кур'єр {ci}: перехід довший за {t.max_leg_min} хв")
            for v in nodes:
                if v in seen:
                    errors.append(f"посилка {v - 1} двічі в плані")
                seen.add(v)
                if c.kind not in problem.allowed[v - 1]:
                    errors.append(f"посилка {v - 1}: недозволений тип {c.kind}")
            dur, _ = trip_timeline(problem, c.kind, nodes, clock)
            clock += dur
        if clock > problem.shift + tol:
            errors.append(f"кур'єр {ci}: зміна {clock:.1f} хв > {problem.shift}")
    for k in problem.kinds:
        if used[k] > problem.instance.couriers.get(k, 0):
            errors.append(f"забагато кур'єрів типу {k}: {used[k]}")
    return errors


TOL = 1e-3


class Cmp:

    def __init__(self, mode: str, alpha: float = 0.5, bounds: Bounds | None = None, tol=TOL):
        if mode == "F" and bounds is None:
            raise ValueError("Для режиму F потрібні межі нормування (bounds)")
        self.mode, self.alpha, self.bounds, self.tol = mode, alpha, bounds, tol
        self.n_ref: int | None = None
        self.ref: float = math.inf

    def value(self, n_unplaced: int, cost: float, time_: float) -> tuple:
        if self.mode == "cost":
            return (n_unplaced, cost, time_)
        if self.mode == "time":
            return (n_unplaced, time_, cost)
        return (n_unplaced, objective(cost, time_, self.alpha, self.bounds), None)

    def update(self, v: tuple) -> None:
        if self.n_ref is None or v[0] < self.n_ref:
            self.n_ref, self.ref = v[0], v[1]
        elif v[0] == self.n_ref and v[1] < self.ref:
            self.ref = v[1]

    def better(self, a: tuple, b: tuple) -> bool:
        if a[0] != b[0]:
            return a[0] < b[0]
        base = min(self.ref, a[1], b[1])
        scale = abs(base) if self.mode != "F" else max(abs(base), 0.01)
        lim = base + self.tol * scale
        ia, ib = a[1] <= lim, b[1] <= lim
        if ia and ib:
            if a[2] is None:
                return False
            return a[2] < b[2] - self.tol * max(abs(b[2]), 1e-9)
        if ia != ib:
            return ia
        return a[1] < b[1] - 1e-12 * max(1.0, abs(b[1]))
