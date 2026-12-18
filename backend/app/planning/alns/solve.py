
import time
from dataclasses import dataclass

from .alns import alns
from .draft import DraftState, draft
from .local import RunResult
from .model import Bounds, Cmp, Problem

FIRST_RUN_SHARE = 0.2


def improve(
    state: DraftState,
    mode: str,
    alpha: float,
    bounds: Bounds | None,
    limit_s: float,
    seed: int = 0,
    **kw,
) -> RunResult:
    cmp = Cmp(mode, alpha, bounds)
    return alns(state, cmp, limit_s, seed, **kw)


def stage(problem, mode, alpha, bounds, limit_s, seed=0, t_end=None, **kw):
    d = draft(problem, mode, alpha, bounds, seed=seed)
    if t_end is not None:
        limit_s = max(0.05, t_end - time.perf_counter())
    return d, improve(d, mode, alpha, bounds, limit_s, seed, **kw)


@dataclass
class Solution:
    result: RunResult
    bounds: Bounds | None
    runs: int
    time_s: float
    stages: tuple = ()


def solve(
    problem: Problem,
    alpha: float,
    total_s: float,
    seed: int = 0,
    **kw,
) -> Solution:
    t0 = time.perf_counter()
    caps = (FIRST_RUN_SHARE * total_s, FIRST_RUN_SHARE * total_s)
    end = t0 + total_s
    if alpha in (0, 1):
        mode = "cost" if alpha == 1 else "time"
        _, res = stage(problem, mode, alpha, None, total_s, seed, t_end=end, **kw)
        return Solution(res, None, 1, time.perf_counter() - t0, (res,))
    _, r1 = stage(problem, "cost", alpha, None, caps[0], seed, t_end=t0 + caps[0], **kw)
    t1 = time.perf_counter()
    _, r2 = stage(problem, "time", alpha, None, caps[1], seed, t_end=min(end, t1 + caps[1]), **kw)
    bounds = Bounds(c_min=r1.cost, c_max=r2.cost, t_min=r2.time, t_max=r1.time)
    if bounds.c_span <= 0 or bounds.t_span <= 0:
        return Solution(r1, bounds, 2, time.perf_counter() - t0, (r1, r2))
    _, r3 = stage(problem, "F", alpha, bounds, total_s, seed, t_end=end, **kw)
    return Solution(r3, bounds, 3, time.perf_counter() - t0, (r1, r2, r3))
