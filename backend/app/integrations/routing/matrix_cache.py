import hashlib
import threading
from collections import OrderedDict
from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np

from app.config import get_settings

POINT_DIGITS = 6

Context = tuple[str, str, float, float, float]
Point = tuple[float, float]


@dataclass(frozen=True)
class MatrixEntry:

    index: dict[Point, int]
    matrix: np.ndarray
    far: np.ndarray
    unreachable: float


def points_digest(points: Sequence[Point]) -> str:
    unique = sorted({(round(lat, POINT_DIGITS), round(lng, POINT_DIGITS)) for lat, lng in points})
    return hashlib.sha1(repr(unique).encode()).hexdigest()


class MatrixCache:

    def __init__(self, capacity: int) -> None:
        self._capacity = max(1, capacity)
        self._lock = threading.Lock()
        self._entries: OrderedDict[tuple[Context, str], MatrixEntry] = OrderedDict()

    def __len__(self) -> int:
        with self._lock:
            return len(self._entries)

    def keys(self) -> list[tuple[Context, str]]:
        with self._lock:
            return list(self._entries)

    def put(
        self,
        context: Context,
        points: Sequence[Point],
        matrix: np.ndarray,
        far: np.ndarray,
        unreachable: float,
    ) -> None:
        first: dict[Point, int] = {}
        for i, point in enumerate(points):
            first.setdefault(point, i)
        rows = list(first.values())
        entry = MatrixEntry(
            index={point: n for n, point in enumerate(first)},
            matrix=np.ascontiguousarray(matrix[np.ix_(rows, rows)]),
            far=far[rows].copy(),
            unreachable=unreachable,
        )
        key = (context, points_digest(list(first)))
        with self._lock:
            self._entries[key] = entry
            self._entries.move_to_end(key)
            while len(self._entries) > self._capacity:
                self._entries.popitem(last=False)

    def cut(
        self, context: Context, origins: np.ndarray, destinations: np.ndarray, same: bool
    ) -> np.ndarray | None:
        o_pts = [(float(a), float(b)) for a, b in origins]
        d_pts = o_pts if same else [(float(a), float(b)) for a, b in destinations]
        with self._lock:
            candidates = [(k, e) for k, e in self._entries.items() if k[0] == context]
        for key, entry in reversed(candidates):
            try:
                oi = np.array([entry.index[p] for p in o_pts], dtype=int)
                di = oi if same else np.array([entry.index[p] for p in d_pts], dtype=int)
            except KeyError:
                continue
            with self._lock:
                if key in self._entries:
                    self._entries.move_to_end(key)
            result = entry.matrix[np.ix_(oi, di)].copy()
            if same:
                dup = (oi[:, None] == di[None, :]) & entry.far[oi][:, None]
                np.fill_diagonal(dup, False)
                result[dup] = entry.unreachable
            return result
        return None


_cache: MatrixCache | None = None
_cache_lock = threading.Lock()


def get_matrix_cache() -> MatrixCache:
    global _cache
    with _cache_lock:
        if _cache is None:
            _cache = MatrixCache(get_settings().matrix_cache_size)
        return _cache


def reset_matrix_cache(cache: MatrixCache | None = None) -> None:
    global _cache
    with _cache_lock:
        _cache = cache
