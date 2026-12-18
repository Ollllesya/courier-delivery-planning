
import time
from dataclasses import dataclass

from .draft import DraftState
from .model import Cmp

FAST_MIN = 2


class Searcher:
    def __init__(self, state: DraftState, cmp: Cmp, rng=None, deadline: float | None = None):
        self.s = state
        self.cmp = cmp
        self.rng = rng
        self.deadline = deadline

    def expired(self) -> bool:
        return self.deadline is not None and time.perf_counter() > self.deadline

    def _cur(self) -> tuple:
        return self.s.value(self.cmp)

    def _done(self) -> None:
        self.cmp.update(self._cur())

    def _fast_better(self, cur: tuple):
        cmp = self.cmp
        b1, b2 = cur[1], cur[2]
        ref, tol = cmp.ref, cmp.tol
        f_mode = cmp.mode == "F"
        eps = 1e-12 * max(1.0, abs(b1))
        b2_tol = tol * max(abs(b2), 1e-9) if b2 is not None else 0.0

        def better(a1: float, a2) -> bool:
            if f_mode and a1 >= b1:
                return False
            base = min(ref, a1, b1)
            scale = max(abs(base), 0.01) if f_mode else abs(base)
            lim = base + tol * scale
            ia, ib = a1 <= lim, b1 <= lim
            if ia and ib:
                if a2 is None:
                    return False
                return a2 < b2 - b2_tol
            if ia != ib:
                return ia
            return a1 < b1 - eps

        return better

    def _polish_o1(self, ci, ri, judge, m, lim, load, svc, base_dur):
        s = self.s
        pri = s.p.pri
        tr = s.couriers[ci].trips[ri]
        nd = tr.nodes
        size = len(nd)
        ext = [*nd, 0]
        legf = [m[ext[k - 1] if k else 0][ext[k]] for k in range(size + 1)]
        if max(legf) > lim:
            return None
        A = [0.0] * (size + 1)
        CA = [load] * (size + 1)
        Wpre = [0.0] * (size + 1)
        Ppre = [0.0] * (size + 1)
        clock = load
        for k in range(size):
            clock += legf[k]
            A[k] = clock
            Wpre[k + 1] = Wpre[k] + pri[nd[k]] * clock
            Ppre[k + 1] = Ppre[k] + pri[nd[k]]
            clock += svc
            CA[k + 1] = clock
        A[size] = clock + legf[size]
        W_S, P_S, A_S = Wpre[size], Ppre[size], A[size]

        for i in range(size):
            node = nd[i]
            pn = pri[node]
            pi_, ni_ = (nd[i - 1] if i else 0), ext[i + 1]
            cut = m[pi_][ni_]
            if cut > lim:
                continue
            mnode = m[node]
            Ai1, CAi = A[i + 1], CA[i]
            base_pre = Wpre[i] + (W_S - Wpre[i + 1])
            for j in range(i):
                u = nd[j - 1] if j else 0
                l1, l2 = m[u][node], mnode[nd[j]]
                if l1 > lim or l2 > lim:
                    continue
                arr = CA[j] + l1
                d1 = arr + svc + l2 - A[j]
                d2 = CAi + d1 + cut - Ai1
                w_new = base_pre + pn * arr + d1 * (Ppre[i] - Ppre[j]) + d2 * (P_S - Ppre[i + 1])
                if judge(A_S + d2 - base_dur, w_new):
                    new = nd[:j] + [node] + nd[j:i] + nd[i + 1 :]
                    s.set_trip(ci, ri, new)
                    self._done()
                    return True
            d1_0 = CAi + cut - Ai1
            for j in range(i + 1, size):
                l2, l3 = m[nd[j]][node], mnode[ext[j + 1]]
                if l2 > lim or l3 > lim:
                    continue
                arr = CA[j + 1] + d1_0 + l2
                d2 = arr + svc + l3 - A[j + 1]
                w_new = (
                    base_pre
                    + pn * arr
                    + d1_0 * (Ppre[j + 1] - Ppre[i + 1])
                    + d2 * (P_S - Ppre[j + 1])
                )
                if judge(A_S + d2 - base_dur, w_new):
                    new = nd[:i] + nd[i + 1 : j + 1] + [node] + nd[j + 1 :]
                    s.set_trip(ci, ri, new)
                    self._done()
                    return True

        Rcum = [0.0] * size
        Bad = [0] * size
        Qpre = [0.0] * (size + 1)
        Upre = [0.0] * (size + 1)
        for k in range(size):
            if k:
                r = m[nd[k]][nd[k - 1]]
                Rcum[k] = Rcum[k - 1] + r
                Bad[k] = Bad[k - 1] + (r > lim)
            Qpre[k + 1] = Qpre[k] + pri[nd[k]] * k
            Upre[k + 1] = Upre[k] + pri[nd[k]] * Rcum[k]
        for i in range(size - 1):
            u = nd[i - 1] if i else 0
            first = nd[i]
            mfirst = m[first]
            mu = m[u]
            CAi = CA[i]
            for j in range(i + 1, size):
                if Bad[j] - Bad[i]:
                    break
                l1, l2 = mu[nd[j]], mfirst[ext[j + 1]]
                if l1 > lim or l2 > lim:
                    continue
                base = CAi + l1
                pseg = Ppre[j + 1] - Ppre[i]
                segw = (
                    base * pseg
                    + svc * (j * pseg - (Qpre[j + 1] - Qpre[i]))
                    + Rcum[j] * pseg
                    - (Upre[j + 1] - Upre[i])
                )
                d2 = base + (j - i) * svc + Rcum[j] - Rcum[i] + svc + l2 - A[j + 1]
                w_new = Wpre[i] + segw + (W_S - Wpre[j + 1]) + d2 * (P_S - Ppre[j + 1])
                if judge(A_S + d2 - base_dur, w_new):
                    new = nd[:i] + nd[i : j + 1][::-1] + nd[j + 1 :]
                    s.set_trip(ci, ri, new)
                    self._done()
                    return True
        return False

    def _polish_trip(self, ci: int, ri: int) -> bool:
        s, cmp = self.s, self.cmp
        c = s.couriers[ci]
        tr = c.trips[ri]
        nodes = tr.nodes
        size = len(nodes)
        if size < 2 or tr.sig == tuple(nodes):
            return False
        t = s.p.types[c.kind]
        m = s.p.ml[c.kind]
        pri = s.p.pri
        lim = t.max_leg_min
        later = sum(x.pi for x in c.trips[ri + 1 :])
        base_dur, base_w, total = tr.dur, tr.w, c.total
        tp = s.p.total_pi
        cur = self._cur()
        better1 = self._fast_better(cur)
        reject = cur[1] * (1 + cmp.tol) * (1 + 1e-9) + 1e-9 if cur[1] > 0 else float("inf")
        mode, alpha, bd = cmp.mode, cmp.alpha, cmp.bounds
        if mode == "F":
            cs = bd.c_span if bd.c_span > 0 else 1.0
            ts = bd.t_span if bd.t_span > 0 else 1.0
            c_min, t_min = bd.c_min, bd.t_min
        load, svc, fee = t.load_min, t.service_min, t.hour_fee
        shift_cap = s.p.shift + 1e-9
        s_cost, s_time = s.cost, s.time

        def finish(clock: float, prev: int, w: float, tail) -> bool:
            for v in tail:
                leg = m[prev][v]
                if leg > lim:
                    return False
                clock += leg
                w += pri[v] * clock
                clock += svc
                prev = v
            leg = m[prev][0]
            if leg > lim:
                return False
            dd = clock + leg - base_dur
            if total + dd > shift_cap:
                return False
            d_cost = fee * dd / 60
            d_time = ((w - base_w) + dd * later) / tp
            c_new, t_new = s_cost + d_cost, s_time + d_time
            if mode == "F":
                f = alpha * (c_new - c_min) / cs + (1 - alpha) * (t_new - t_min) / ts
                return f < cur[1] and better1(f, None)
            a1, a2 = (c_new, t_new) if mode == "cost" else (t_new, c_new)
            return a1 <= reject and better1(a1, a2)

        def judge(dd: float, w_new: float) -> bool:
            if total + dd > shift_cap:
                return False
            c_new, t_new = s_cost + fee * dd / 60, s_time + ((w_new - base_w) + dd * later) / tp
            if mode == "F":
                f = alpha * (c_new - c_min) / cs + (1 - alpha) * (t_new - t_min) / ts
                return f < cur[1] and better1(f, None)
            a1, a2 = (c_new, t_new) if mode == "cost" else (t_new, c_new)
            return a1 <= reject and better1(a1, a2)

        if size >= FAST_MIN:
            res = self._polish_o1(ci, ri, judge, m, lim, load, svc, base_dur)
            if res is not None:
                if not res:
                    tr.sig = tuple(nodes)
                return res

        for i in range(size):
            node = nodes[i]
            rest = nodes[:i] + nodes[i + 1 :]
            pc, pp, pw = load, 0, 0.0
            for j in range(size):
                if j != i and finish(pc, pp, pw, [node] + rest[j:]):
                    new = rest[:j] + [node] + rest[j:]
                    s.set_trip(ci, ri, new)
                    self._done()
                    return True
                if j < size - 1:
                    v = rest[j]
                    leg = m[pp][v]
                    if leg > lim:
                        break
                    pc += leg
                    pw += pri[v] * pc
                    pc += svc
                    pp = v
        pc, pp, pw = load, 0, 0.0
        for i in range(size - 1):
            for j in range(i + 1, size):
                if finish(pc, pp, pw, nodes[i : j + 1][::-1] + nodes[j + 1 :]):
                    new = nodes[:i] + nodes[i : j + 1][::-1] + nodes[j + 1 :]
                    s.set_trip(ci, ri, new)
                    self._done()
                    return True
            v = nodes[i]
            leg = m[pp][v]
            if leg > lim:
                break
            pc += leg
            pw += pri[v] * pc
            pc += svc
            pp = v
        tr.sig = tuple(nodes)
        return False

    def polish_courier(self, ci: int) -> bool:
        s = self.s
        if not s.couriers[ci].trips:
            return False
        improved = False
        while not self.expired():
            changed = False
            for ri in range(len(s.couriers[ci].trips)):
                while not self.expired() and self._polish_trip(ci, ri):
                    changed = True
            if not changed:
                break
            improved = True
        if s.smith(ci):
            improved = True
        if improved:
            self._done()
        return improved

    def _merge_into(self, kind: str, base: list[int], add: list[int]) -> list[int] | None:
        s = self.s
        t = s.p.types[kind]
        m = s.p.ml[kind]
        wt, vol = s.p.wt, s.p.vol
        lim = t.max_leg_min
        out = list(base)
        for v in sorted(add, key=lambda x: -wt[x]):
            best_delta = best_pos = None
            u = 0
            mu = m[0]
            mv = m[v]
            for pos in range(len(out) + 1):
                w = out[pos] if pos < len(out) else 0
                if mu[v] <= lim and mv[w] <= lim:
                    delta = mu[v] + mv[w] - mu[w]
                    if best_delta is None or delta < best_delta:
                        best_delta, best_pos = delta, pos
                if pos < len(out):
                    u = out[pos]
                    mu = m[u]
            if best_pos is None:
                return None
            out.insert(best_pos, v)
        if sum(wt[v] for v in out) > t.max_trip_kg:
            return None
        if sum(vol[v] for v in out) > t.max_trip_l:
            return None
        return out

    def merge_courier(self, ci: int) -> bool:
        s, cmp = self.s, self.cmp
        c = s.couriers[ci]
        if len(c.trips) < 2:
            return False
        cur = self._cur()
        for r1 in range(len(c.trips)):
            for r2 in range(len(c.trips)):
                if r1 == r2 or self.expired():
                    continue
                snap = [list(tr.nodes) for tr in c.trips]
                merged = self._merge_into(c.kind, snap[r2], snap[r1])
                if merged is None:
                    continue
                new = [merged if r == r2 else snap[r] for r in range(len(snap)) if r != r1]
                s.set_courier_trips(ci, new)
                if c.total <= s.p.shift + 1e-9:
                    self.polish_courier(ci)
                    val = self._cur()
                    if c.total <= s.p.shift + 1e-9 and cmp.better(val, cur):
                        self._done()
                        return True
                s.set_courier_trips(ci, snap)
                cur = self._cur()
        return False

    def removal_effect(self, ci: int, ri: int, pos: int):
        s = self.s
        c = s.couriers[ci]
        tr = c.trips[ri]
        t = s.p.types[c.kind]
        m = s.p.ml[c.kind]
        nodes = tr.nodes
        v = nodes[pos]
        u = nodes[pos - 1] if pos else 0
        w = nodes[pos + 1] if pos + 1 < len(nodes) else 0
        if m[u][w] > t.max_leg_min:
            return None
        delta = m[u][v] + m[v][w] - m[u][w] + t.service_min
        if len(nodes) == 1:
            delta += t.load_min
        pi_after = tr.suf[pos + 1] + sum(x.pi for x in c.trips[ri + 1 :])
        d_time = -(s.p.pri[v] * tr.arr[pos] + delta * pi_after) / s.p.total_pi
        d_cost = -t.hour_fee * delta / 60
        if sum(len(x.nodes) for x in c.trips) == 1:
            d_cost -= t.fixed_fee
        return d_cost, d_time


def finalize(state: DraftState, cmp: Cmp, deadline: float | None = None) -> None:
    cmp.update(state.value(cmp))
    sr = Searcher(state, cmp, deadline=deadline)
    for ci, c in enumerate(state.couriers):
        if c.trips:
            sr.polish_courier(ci)
    state.dirty.clear()



@dataclass
class RunResult:
    state: DraftState
    value: tuple
    elapsed: float
    iterations: int

    @property
    def cost(self) -> float:
        return self.state.cost

    @property
    def time(self) -> float:
        return self.state.time

    @property
    def n_unplaced(self) -> int:
        return len(self.state.unplaced)
