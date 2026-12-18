
import math
import time

import numpy as np

from .draft import DraftState, insert_parcels
from .local import RunResult, Searcher
from .model import Cmp

OPERATORS = ("worst", "neighbors", "courier", "random")
MAX_Q = 30
MIN_Q = 3
Q_LO, Q_HI = 0.10, 0.20
SEGMENT = 10


def _gains(state: DraftState, cmp: Cmp, sr: Searcher) -> dict[int, float]:
    cs = cmp.bounds.c_span if cmp.bounds and cmp.bounds.c_span > 0 else 1.0
    ts = cmp.bounds.t_span if cmp.bounds and cmp.bounds.t_span > 0 else 1.0
    out = {}
    for ci, c in enumerate(state.couriers):
        for ri, tr in enumerate(c.trips):
            for pos, v in enumerate(tr.nodes):
                eff = sr.removal_effect(ci, ri, pos)
                if eff is None:
                    out[v - 1] = 0.0
                    continue
                dc, dt = -eff[0], -eff[1]
                if cmp.mode == "cost":
                    out[v - 1] = dc
                elif cmp.mode == "time":
                    out[v - 1] = dt
                else:
                    out[v - 1] = cmp.alpha * dc / cs + (1 - cmp.alpha) * dt / ts
    return out


def _choose(op: str, state: DraftState, q: int, rng, cmp: Cmp, sr: Searcher) -> list[int]:
    placed = [v - 1 for v in state.where]
    q = min(q, len(placed))
    if op == "random":
        return [int(x) for x in rng.choice(placed, size=q, replace=False)]
    if op == "worst":
        gains = _gains(state, cmp, sr)
        ranked = sorted(placed, key=lambda i: -gains[i])
        out = []
        while len(out) < q:
            out.append(ranked.pop(int(len(ranked) * rng.random() ** 3)))
        return out
    if op == "neighbors":
        seed_id = int(rng.choice(placed))
        out = [seed_id]
        for j in state.p.knn(seed_id):
            if len(out) >= q:
                break
            if j in state.where:
                out.append(j - 1)
        return out
    if op == "courier":
        active = [ci for ci, c in enumerate(state.couriers) if c.trips]
        ids = [v - 1 for v in state.nodes_of(int(rng.choice(active)))]
        if len(ids) > MAX_Q:
            ids = [int(x) for x in rng.choice(ids, size=MAX_Q, replace=False)]
        return ids
    raise ValueError(op)


def alns(
    draft_state: DraftState,
    cmp: Cmp,
    limit_s: float,
    seed: int = 0,
    max_iters: int | None = None,
) -> RunResult:
    t0 = time.perf_counter()
    deadline = t0 + limit_s
    rng = np.random.default_rng(seed)
    cur = draft_state.clone()
    cmp.update(cur.value(cmp))
    best = cur.clone()
    cur_val = best_val = cur.value(cmp)
    scale = abs(best_val[1]) if cmp.mode != "F" else max(abs(best_val[1]), 0.01)
    theta0 = 0.005 * scale / math.log(2)
    weights = dict.fromkeys(OPERATORS, 1.0)
    points = dict.fromkeys(OPERATORS, 0.0)
    uses = dict.fromkeys(OPERATORS, 0)
    it = 0
    while True:
        elapsed = time.perf_counter() - t0
        if elapsed >= limit_s or (max_iters is not None and it >= max_iters):
            break
        progress = max(elapsed / limit_s, it / max_iters if max_iters else 0.0)
        theta = theta0 * (1 - progress)
        w = np.array([weights[o] for o in OPERATORS])
        op = OPERATORS[int(rng.choice(len(OPERATORS), p=w / w.sum()))]
        cand = cur.clone()
        cand.dirty.clear()
        sr = Searcher(cand, cmp, rng, deadline)
        n_placed = len(cand.where)
        if n_placed == 0:
            break
        q = max(MIN_Q, min(MAX_Q, int(n_placed * rng.uniform(Q_LO, Q_HI))))
        removed = _choose(op, cand, q, rng, cmp, sr)
        removed += cand.remove(removed)
        redo = removed + sorted(cand.unplaced)
        cand.unplaced.clear()
        singles = [i for i in redo if len(cand.p.allowed[i]) == 1]
        rest = [i for i in redo if len(cand.p.allowed[i]) > 1]
        rng.shuffle(singles)
        rng.shuffle(rest)
        insert_parcels(cand, singles + rest, cmp.mode, cmp.alpha, cmp.bounds)
        touched = sorted({cand.where[v][0] for v in cand.dirty if v in cand.where})
        cand.dirty.clear()
        for ci in touched:
            sr.polish_courier(ci)
        for ci in touched:
            if sr.merge_courier(ci):
                sr.polish_courier(ci)
        val = cand.value(cmp)
        it += 1
        uses[op] += 1
        if cmp.better(val, best_val):
            best, best_val = cand.clone(), val
            cur, cur_val = cand, val
            cmp.update(val)
            points[op] += 3
        elif cmp.better(val, cur_val):
            cur, cur_val = cand, val
            points[op] += 2
        elif (
            val[0] == cur_val[0]
            and theta > 0
            and rng.random() < math.exp(-max(val[1] - cur_val[1], 0.0) / theta)
        ):
            cur, cur_val = cand, val
            points[op] += 1
        if it % SEGMENT == 0:
            for o in OPERATORS:
                if uses[o]:
                    weights[o] = 0.8 * weights[o] + 0.2 * points[o] / uses[o]
                points[o], uses[o] = 0.0, 0
    return RunResult(best, best_val, time.perf_counter() - t0, it)
