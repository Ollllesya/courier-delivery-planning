import datetime as dt
import logging
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import cast

from sqlalchemy import select

from app.config import get_settings
from app.db.models import CourierType, Parcel
from app.db.session import get_session_factory
from app.domain.clock import today_in
from app.domain.models import Coordinate, CourierKind
from app.integrations.routing.matrix_cache import get_matrix_cache
from app.integrations.routing.osm_graph import READY, get_store
from app.integrations.routing.osm_travel_time import OsmnxTravelTime
from app.planning.interface import TypeParams
from app.repositories import plan_repository

logger = logging.getLogger(__name__)

ALL = "all"
PATHS = "paths"
BACKGROUND_CHUNK = 1
BACKGROUND_PAUSE_S = 0.002
WAIT_LIMIT_S = 60.0

Job = Callable[[dt.date], None]


@dataclass
class _State:
    pending: dict[object, float] = field(default_factory=dict)
    running: dt.date | None = None
    running_all: bool = False
    running_paths: bool = False
    stop: bool = False


class MatrixPrecomputer:

    def __init__(
        self,
        job: Job,
        delay_s: float,
        expand_all: Callable[[], list[dt.date]],
        paths_job: Callable[[int], None] | None = None,
    ) -> None:
        self._job = job
        self._paths_job = paths_job
        self._delay_s = delay_s
        self._expand_all = expand_all
        self._cond = threading.Condition()
        self._state = _State()
        self._thread: threading.Thread | None = None
        self.jobs_done = 0

    def schedule(self, date: dt.date | str | tuple[str, int], delay_s: float | None = None) -> None:
        with self._cond:
            delay = self._delay_s if delay_s is None else delay_s
            self._state.pending[date] = time.monotonic() + delay
            self._ensure_thread()
            self._cond.notify_all()

    def schedule_all(self) -> None:
        self.schedule(ALL)

    def schedule_paths(self, plan_id: int) -> None:
        self.schedule((PATHS, plan_id), delay_s=0.0)

    def pending_count(self) -> int:
        with self._cond:
            return len(self._state.pending)

    def _ensure_thread(self) -> None:
        if self._thread is None or not self._thread.is_alive():
            self._state.stop = False
            self._thread = threading.Thread(
                target=self._loop, name="matrix-precompute", daemon=True
            )
            self._thread.start()

    def wait_if_running(self, date: dt.date, timeout: float = WAIT_LIMIT_S) -> float:
        started = time.monotonic()
        with self._cond:
            while self._is_running(date) and time.monotonic() - started < timeout:
                self._cond.wait(0.1)
        return time.monotonic() - started

    def wait_idle(self, timeout: float = 60.0) -> bool:
        deadline = time.monotonic() + timeout
        with self._cond:
            while self._busy():
                if time.monotonic() >= deadline:
                    return False
                self._cond.wait(0.05)
        return True

    def _busy(self) -> bool:
        state = self._state
        return bool(
            state.pending or state.running is not None or state.running_all or state.running_paths
        )

    def _is_running(self, date: dt.date) -> bool:
        return self._state.running == date or self._state.running_all

    def stop(self) -> None:
        with self._cond:
            self._state.stop = True
            self._cond.notify_all()

    def _loop(self) -> None:
        while True:
            with self._cond:
                while not self._state.stop:
                    if not self._state.pending:
                        self._cond.wait()
                        continue
                    key, due = min(self._state.pending.items(), key=lambda item: item[1])
                    wait = due - time.monotonic()
                    if wait <= 0:
                        break
                    self._cond.wait(wait)
                else:
                    return
                del self._state.pending[key]
                if key == ALL:
                    self._state.running_all = True
                elif isinstance(key, tuple):
                    self._state.running_paths = True
                else:
                    self._state.running = cast(dt.date, key)
            try:
                if isinstance(key, tuple):
                    if self._paths_job is not None:
                        self._paths_job(key[1])
                    continue
                dates = self._expand_all() if key == ALL else [cast(dt.date, key)]
                for date in dates:
                    if key == ALL:
                        with self._cond:
                            self._state.running = date
                    self._job(date)
            except Exception:
                logger.exception("Фоновий розрахунок матриць не вдався")
            finally:
                with self._cond:
                    self._state.running = None
                    self._state.running_all = False
                    self._state.running_paths = False
                    self.jobs_done += 1
                    self._cond.notify_all()



def precompute_for_date(date: dt.date) -> None:
    from app.services.plan_service import (
        _type_params,
    )

    settings = get_settings()
    store = get_store()
    with get_session_factory()() as db:
        depot = plan_repository.get_configured_depot(db)
        parcels = list(
            db.scalars(
                select(Parcel)
                .where(Parcel.delivery_date == date, Parcel.status == "new")
                .where(Parcel.lat.is_not(None), Parcel.lng.is_not(None))
                .order_by(Parcel.id)
            )
        )
        rows = list(db.scalars(select(CourierType)))
        params: dict[CourierKind, TypeParams] = {CourierKind(r.type): _type_params(r) for r in rows}
    if depot is None or not parcels or not params:
        return
    state, _ = store.status()
    if state != READY or store.is_far_from(depot.lat, depot.lng):
        logger.info("Матриці на %s не рахуються: граф доріг не готовий", date)
        return
    points = [
        Coordinate(depot.lat, depot.lng),
        *(Coordinate(cast(float, p.lat), cast(float, p.lng)) for p in parcels),
    ]
    provider = OsmnxTravelTime(
        store.bundle(),
        params,
        settings.osm_max_snap_m,
        get_matrix_cache(),
        chunk=BACKGROUND_CHUNK,
        pause_s=BACKGROUND_PAUSE_S,
    )
    started = time.perf_counter()
    for kind in params:
        provider.matrix(kind, points, points)
    logger.info(
        "Матриці на %s: точок=%d, пораховано=%d, з кешу=%d, час=%.2f с",
        date,
        len(points),
        provider.computed,
        provider.from_cache,
        time.perf_counter() - started,
    )


def upcoming_dates() -> list[dt.date]:
    today = today_in(get_settings().timezone)
    with get_session_factory()() as db:
        stmt = (
            select(Parcel.delivery_date)
            .where(Parcel.status == "new", Parcel.delivery_date >= today)
            .distinct()
            .order_by(Parcel.delivery_date)
        )
        return list(db.scalars(stmt))


_instance: MatrixPrecomputer | None = None
_instance_lock = threading.Lock()


def get_precomputer() -> MatrixPrecomputer:
    global _instance
    with _instance_lock:
        if _instance is None:
            _instance = MatrixPrecomputer(
                precompute_for_date,
                get_settings().matrix_precompute_delay_s,
                upcoming_dates,
                _compute_paths,
            )
        return _instance


def reset_precomputer(instance: MatrixPrecomputer | None = None) -> None:
    global _instance
    with _instance_lock:
        if _instance is not None:
            _instance.stop()
        _instance = instance


def enabled() -> bool:
    settings = get_settings()
    return settings.matrix_precompute and settings.travel_time == "osm"


def schedule(*dates: dt.date) -> None:
    if not enabled():
        return
    precomputer = get_precomputer()
    for date in dates:
        precomputer.schedule(date)


def _compute_paths(plan_id: int) -> None:
    from app.services.path_service import compute_plan_paths

    compute_plan_paths(plan_id)


def paths_enabled() -> bool:
    return get_settings().travel_time == "osm"


def schedule_paths(plan_id: int) -> None:
    if paths_enabled():
        get_precomputer().schedule_paths(plan_id)


def schedule_all() -> None:
    if enabled():
        get_precomputer().schedule_all()


def schedule_startup() -> None:
    if not enabled():
        return
    today = today_in(get_settings().timezone)
    schedule(today, today + dt.timedelta(days=1))
    store = get_store()
    if schedule_all not in store.reload_listeners:
        store.reload_listeners.append(schedule_all)


def wait_if_running(date: dt.date) -> float:
    if not enabled():
        return 0.0
    return get_precomputer().wait_if_running(date)
