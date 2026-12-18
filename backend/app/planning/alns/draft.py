
import itertools
from dataclasses import dataclass, field

from .model import TOL, Bounds, Cmp, CourierPlan, Plan, Problem


@dataclass
class _Trip:
    nodes: list[int] = field(default_factory=list)
    weight: float = 0.0
    volume: float = 0.0
    dur: float = 0.0
    start: float = 0.0
    arr: list[float] = field(default_factory=list)
    suf: list[float] = field(default_factory=list)
    pi: float = 0.0
    w: float = 0.0
    sig: tuple | None = None


@dataclass
class _Courier:
    kind: str
    trips: list[_Trip] = field(default_factory=list)
    total: float = 0.0
    num: float = 0.0


@dataclass(frozen=True)
class Variant:

    courier: int | None
    kind: str
    trip: int | None
    pos: int
    d_cost: float
    d_time: float
    delta: float
    new_courier: bool


class DraftState:
    def __init__(self, problem: Problem, k_neighbors: int | None = 20):
        self.p = problem
        self.k = k_neighbors
        self.couriers: list[_Courier] = []
        self.where: dict[int, tuple[int, int]] = {}
        self.used = dict.fromkeys(problem.kinds, 0)
        self.cost = 0.0
        self.time = 0.0
        self.unplaced: set[int] = set()
        self.dirty: set[int] = set()

    def clone(self) -> "DraftState":
        s = DraftState.__new__(DraftState)
        s.p, s.k = self.p, self.k
        s.couriers = [
            _Courier(
                c.kind,
                [
                    _Trip(
                        list(t.nodes),
                        t.weight,
                        t.volume,
                        t.dur,
                        t.start,
                        list(t.arr),
                        list(t.suf),
                        t.pi,
                        t.w,
                    )
                    for t in c.trips
                ],
                c.total,
                c.num,
            )
            for c in self.couriers
        ]
        s.where, s.used = dict(self.where), dict(self.used)
        s.cost, s.time, s.unplaced = self.cost, self.time, set(self.unplaced)
        s.dirty = set(self.dirty)
        return s

    def _recompute(self, ci: int) -> None:
        c = self.couriers[ci]
        p = self.p
        t = p.types[c.kind]
        m = p.ml[c.kind]
        pri, wt, vol = p.pri, p.wt, p.vol
        clock = 0.0
        num = 0.0
        for ri, tr in enumerate(c.trips):
            tr.start = clock
            now = clock + t.load_min
            prev = 0
            arr = []
            w = 0.0
            weight = volume = 0.0
            for v in tr.nodes:
                now += m[prev][v]
                arr.append(now)
                w += pri[v] * (now - clock)
                now += t.service_min
                prev = v
                weight += wt[v]
                volume += vol[v]
                self.where[v] = (ci, ri)
            now += m[prev][0]
            tr.arr, tr.w, tr.dur = arr, w, now - clock
            tr.weight, tr.volume = weight, volume
            tr.suf = [0.0] * (len(tr.nodes) + 1)
            for j in range(len(tr.nodes) - 1, -1, -1):
                tr.suf[j] = tr.suf[j + 1] + pri[tr.nodes[j]]
            tr.pi = tr.suf[0]
            num += w + clock * tr.pi
            clock = now
        c.total, c.num = clock, num
        self.dirty.update(v for tr in c.trips for v in tr.nodes)

    def refresh_totals(self) -> None:
        cost = num = 0.0
        used = dict.fromkeys(self.p.kinds, 0)
        for c in self.couriers:
            if c.trips:
                t = self.p.types[c.kind]
                cost += t.fixed_fee + t.hour_fee * c.total / 60
                num += c.num
                used[c.kind] += 1
        self.cost, self.time, self.used = cost, num / self.p.total_pi, used

    def value(self, cmp: Cmp) -> tuple:
        return cmp.value(len(self.unplaced), self.cost, self.time)

    def _eval(self, node: int, ci: int | None, kind: str, ri: int | None, pos: int):
        t = self.p.types[kind]
        m = self.p.ml[kind]
        w_i, v_i = self.p.wt[node], self.p.vol[node]
        pi_i = self.p.pri[node]
        if ri is None:
            u = w = 0
            total = 0.0 if ci is None else self.couriers[ci].total
            tau = total + t.load_min + m[0][node]
            delta = t.load_min + m[0][node] + m[node][0] + t.service_min
            pi_after = 0.0
            if w_i > t.max_trip_kg or v_i > t.max_trip_l:
                return None
        else:
            c = self.couriers[ci]
            tr = c.trips[ri]
            if tr.weight + w_i > t.max_trip_kg or tr.volume + v_i > t.max_trip_l:
                return None
            u = tr.nodes[pos - 1] if pos > 0 else 0
            w = tr.nodes[pos] if pos < len(tr.nodes) else 0
            total = c.total
            delta = m[u][node] + m[node][w] - m[u][w] + t.service_min
            if pos > 0:
                tau = tr.arr[pos - 1] + t.service_min + m[u][node]
            else:
                tau = tr.start + t.load_min + m[0][node]
            pi_after = tr.suf[pos] + sum(x.pi for x in c.trips[ri + 1 :])
        if m[u][node] > t.max_leg_min or m[node][w] > t.max_leg_min:
            return None
        if total + delta > self.p.shift:
            return None
        d_cost = t.hour_fee * delta / 60 + (t.fixed_fee if ci is None else 0.0)
        d_time = (pi_i * tau + delta * pi_after) / self.p.total_pi
        return d_cost, d_time, delta

    def variants(self, i: int) -> list[Variant]:
        node = i + 1
        allowed = self.p.allowed[i]
        out: list[Variant] = []
        seen_pos: set[tuple[int, int, int]] = set()

        def add(ci, kind, ri, pos, new_courier=False):
            res = self._eval(node, ci, kind, ri, pos)
            if res is not None:
                out.append(Variant(ci, kind, ri, pos, *res, new_courier))

        order = self.p.neighbors(allowed[0])[i]
        near, found = [], False
        where, couriers = self.where, self.couriers
        for j in order:
            if j not in where:
                continue
            near.append(j)
            found = found or couriers[where[j][0]].kind in allowed
            if found and self.k is not None and len(near) >= self.k:
                break
        for j in near:
            ci, ri = where[j]
            kind = couriers[ci].kind
            if kind not in allowed:
                continue
            p = couriers[ci].trips[ri].nodes.index(j)
            for pos in (p, p + 1):
                if (ci, ri, pos) not in seen_pos:
                    seen_pos.add((ci, ri, pos))
                    add(ci, kind, ri, pos)
        P = self.p
        w_i, v_i, pi_i, tp = P.wt[node], P.vol[node], P.pri[node], P.total_pi
        kc: dict[str, tuple | None] = {}
        for ci, c in enumerate(couriers):
            if not c.trips or c.kind not in allowed:
                continue
            kind = c.kind
            if kind not in kc:
                t = P.types[kind]
                m = P.ml[kind]
                m0n, mn0 = m[0][node], m[node][0]
                if (
                    w_i > t.max_trip_kg
                    or v_i > t.max_trip_l
                    or m0n > t.max_leg_min
                    or mn0 > t.max_leg_min
                ):
                    kc[kind] = None
                else:
                    delta = t.load_min + m0n + mn0 + t.service_min
                    kc[kind] = (delta, t.hour_fee * delta / 60, t.load_min, m0n)
            k = kc[kind]
            if k is None:
                continue
            delta, d_cost, load, m0n = k
            total = c.total
            if total + delta > P.shift:
                continue
            tau = total + load + m0n
            out.append(
                Variant(ci, kind, None, 0, d_cost, pi_i * tau / tp, delta, False)
            )
        for kind in allowed:
            if self.used[kind] < self.p.instance.couriers.get(kind, 0):
                add(None, kind, None, 0, new_courier=True)
        return out

    def apply(self, i: int, v: Variant) -> None:
        node = i + 1
        ci = v.courier
        if ci is None:
            for idx, c in enumerate(self.couriers):
                if c.kind == v.kind and not c.trips:
                    ci = idx
                    break
            else:
                self.couriers.append(_Courier(v.kind))
                ci = len(self.couriers) - 1
        c = self.couriers[ci]
        if v.trip is None:
            c.trips.append(_Trip([node]))
        else:
            c.trips[v.trip].nodes.insert(v.pos, node)
        self.unplaced.discard(i)
        self._recompute(ci)
        self.refresh_totals()

    def remove(self, ids: list[int]) -> list[int]:
        touched: set[int] = set()
        for i in ids:
            ci, ri = self.where.pop(i + 1)
            self.couriers[ci].trips[ri].nodes.remove(i + 1)
            touched.add(ci)
        ejected: list[int] = []
        for ci in sorted(touched):
            c = self.couriers[ci]
            m = self.p.ml[c.kind]
            limit = self.p.types[c.kind].max_leg_min
            for tr in c.trips:
                while tr.nodes:
                    legs = [0, *tr.nodes, 0]
                    bad = next(
                        ((a, b) for a, b in itertools.pairwise(legs) if m[a][b] > limit), None
                    )
                    if bad is None:
                        break
                    v = bad[1] or bad[0]
                    tr.nodes.remove(v)
                    self.where.pop(v, None)
                    ejected.append(v - 1)
            c.trips = [t for t in c.trips if t.nodes]
            self._recompute(ci)
        self.refresh_totals()
        return ejected

    def set_trip(self, ci: int, ri: int, nodes: list[int]) -> None:
        self.couriers[ci].trips[ri].nodes = list(nodes)
        self._recompute(ci)
        self.refresh_totals()

    def set_courier_trips(self, ci: int, trips: list[list[int]]) -> None:
        c = self.couriers[ci]
        c.trips = [_Trip(list(x)) for x in trips if x]
        self._recompute(ci)
        self.refresh_totals()

    def smith(self, ci: int) -> bool:
        c = self.couriers[ci]
        order = sorted(range(len(c.trips)), key=lambda r: c.trips[r].dur / c.trips[r].pi)
        if order == list(range(len(c.trips))):
            return False
        c.trips = [c.trips[r] for r in order]
        self._recompute(ci)
        self.refresh_totals()
        return True

    def nodes_of(self, ci: int) -> list[int]:
        return [v for tr in self.couriers[ci].trips for v in tr.nodes]

    def to_plan(self) -> Plan:
        return [
            CourierPlan(c.kind, [list(t.nodes) for t in c.trips]) for c in self.couriers if c.trips
        ]



def pick(options: list[Variant], mode: str, alpha: float, bounds: Bounds | None) -> Variant:
    cs = bounds.c_span if bounds and bounds.c_span > 0 else 1.0
    ts = bounds.t_span if bounds and bounds.t_span > 0 else 1.0
    if mode == "cost":
        keys = [(v.d_cost, v.d_time) for v in options]
    elif mode == "time":
        keys = [(v.d_time, v.d_cost) for v in options]
    else:
        keys = [(alpha * v.d_cost / cs + (1 - alpha) * v.d_time / ts,) for v in options]
    idx = list(range(len(options)))
    for level in range(len(keys[0])):
        low = min(keys[j][level] for j in idx)
        limit = low + TOL * abs(low)
        idx = [j for j in idx if keys[j][level] <= limit]
    return options[min(idx, key=lambda j: (options[j].new_courier, options[j].delta, j))]


def insert_parcels(state: DraftState, ids: list[int], mode: str, alpha, bounds) -> None:
    for i in ids:
        options = state.variants(i)
        if not options:
            state.unplaced.add(i)
            continue
        state.apply(i, pick(options, mode, alpha, bounds))


def placement_order(problem: Problem) -> list[int]:
    inst = problem.instance.parcels
    ids = [p.id for p in inst if p.id not in problem.excluded]
    far = problem.ml[problem.far_kind][0]
    single = lambda i: 0 if len(problem.allowed[i]) == 1 else 1
    return sorted(
        ids,
        key=lambda i: (
            single(i),
            -inst[i].priority,
            -far[i + 1],
            -inst[i].weight,
            -inst[i].volume,
            i,
        ),
    )


def draft(
    problem: Problem,
    mode: str = "F",
    alpha: float = 0.5,
    bounds: Bounds | None = None,
    k_neighbors: int | None = 20,
    seed: int = 0,
) -> DraftState:
    if mode == "F" and bounds is None:
        raise ValueError("Для режиму F потрібні межі нормування (bounds)")
    state = DraftState(problem, k_neighbors)
    insert_parcels(state, placement_order(problem), mode, alpha, bounds)
    from .local import finalize

    finalize(state, Cmp(mode, alpha, bounds))
    return state
