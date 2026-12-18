import logging
import threading
import time
from collections import OrderedDict
from collections.abc import Iterable

from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.config import get_settings
from app.db.models import Courier, CourierType, Depot, Parcel, Plan, Trip
from app.db.session import get_session_factory
from app.domain.models import Coordinate, CourierKind
from app.integrations.routing.osm_graph import READY, get_store
from app.integrations.routing.osm_path import trip_path
from app.services import matrix_service

logger = logging.getLogger(__name__)

CACHE_SIZE = 400
BACKGROUND_PAUSE_S = 0.002

PathKey = tuple[int, str, tuple[str, ...]]
Path = list[Coordinate]


class PathCache:

    def __init__(self, capacity: int = CACHE_SIZE) -> None:
        self._capacity = capacity
        self._lock = threading.Lock()
        self._items: OrderedDict[PathKey, Path] = OrderedDict()

    def __len__(self) -> int:
        with self._lock:
            return len(self._items)

    def get(self, key: PathKey) -> Path | None:
        with self._lock:
            path = self._items.get(key)
            if path is not None:
                self._items.move_to_end(key)
            return path

    def put(self, key: PathKey, path: Path) -> None:
        with self._lock:
            self._items[key] = path
            self._items.move_to_end(key)
            while len(self._items) > self._capacity:
                self._items.popitem(last=False)


_cache = PathCache()


def get_path_cache() -> PathCache:
    return _cache


def reset_path_cache(cache: PathCache | None = None) -> None:
    global _cache
    _cache = cache or PathCache()


def path_key(trip: Trip, version: str) -> PathKey:
    return trip.id, version, tuple(stop.parcel_id for stop in trip.stops)


def paths_for(trips: Iterable[Trip], plan_id: int) -> dict[int, Path | None]:
    trips = list(trips)
    empty: dict[int, Path | None] = {trip.id: None for trip in trips}
    if not matrix_service.paths_enabled() or not trips:
        return empty
    store = get_store()
    state, _ = store.status()
    if state != READY or store.meta() is None:
        return empty
    version = store.bundle().version
    cache = get_path_cache()
    result = {trip.id: cache.get(path_key(trip, version)) for trip in trips}
    if any(path is None for path in result.values()):
        matrix_service.schedule_paths(plan_id)
    return result


def compute_plan_paths(plan_id: int) -> None:
    from app.services.plan_service import (
        _type_params,
    )

    settings = get_settings()
    store = get_store()
    state, _ = store.status()
    if state != READY:
        return
    bundle = store.bundle()
    cache = get_path_cache()
    started = time.perf_counter()
    done = 0
    with get_session_factory()() as db:
        plan = db.scalars(
            select(Plan)
            .where(Plan.id == plan_id)
            .options(selectinload(Plan.trips).selectinload(Trip.stops))
        ).first()
        if plan is None:
            return
        params = {CourierKind(r.type): _type_params(r) for r in db.scalars(select(CourierType))}
        couriers = {c.id: c for c in db.scalars(select(Courier))}
        depots = {d.id: d for d in db.scalars(select(Depot))}
        ids = {s.parcel_id for t in plan.trips for s in t.stops}
        parcels = (
            {p.id: p for p in db.scalars(select(Parcel).where(Parcel.id.in_(ids)))} if ids else {}
        )
        for trip in plan.trips:
            key = path_key(trip, bundle.version)
            if cache.get(key) is not None:
                continue
            depot = depots.get(trip.depot_id)
            courier = couriers.get(trip.courier_id)
            stops = [parcels.get(s.parcel_id) for s in trip.stops]
            if depot is None or courier is None or any(p is None or p.lat is None for p in stops):
                continue
            center = Coordinate(depot.lat, depot.lng)
            inner = [Coordinate(p.lat, p.lng) for p in stops if p is not None]
            kind = CourierKind(courier.type)
            path = trip_path(
                bundle,
                kind,
                params[kind],
                [center, *inner, center],
                settings.osm_max_snap_m,
                pause_s=BACKGROUND_PAUSE_S,
            )
            if path is not None:
                cache.put(key, path)
                done += 1
    logger.info(
        "Геометрія рейсів плану %s: рейсів=%d, час=%.2f с",
        plan_id,
        done,
        time.perf_counter() - started,
    )
