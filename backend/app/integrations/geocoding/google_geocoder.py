import datetime as dt
import logging
import math
import threading
from collections.abc import Callable
from typing import Any, Protocol

import httpx
from sqlalchemy.orm import Session, sessionmaker

from app.db.models.geocode_cache import GeocodeCache
from app.domain.models import Coordinate
from app.integrations.geocoding.base import GeocodeResult, GeocodingUnavailable
from app.integrations.geocoding.cache_expiry import is_expired

logger = logging.getLogger(__name__)

GEOCODE_URL = "https://maps.googleapis.com/maps/api/geocode/json"
COUNTRY = "UA"
REQUEST_TIMEOUT_SECONDS = 10.0
MAX_KEY_LENGTH = 300
DEFAULT_TTL_DAYS = 30
DEFAULT_NOT_FOUND_TTL_DAYS = 7
BOUNDS_RADIUS_KM = 15.0
KM_PER_DEGREE = 111.195
ADDRESS_TYPES = {
    "street_address",
    "premise",
    "subpremise",
    "route",
    "establishment",
    "point_of_interest",
}
BUILDING_TYPES = ADDRESS_TYPES - {"route"}
DEFAULT_MAX_DISTANCE_KM = 15.0

STATUS_MESSAGES = {
    "OVER_QUERY_LIMIT": "Перевищено квоту геокодера Google",
    "OVER_DAILY_LIMIT": "Перевищено квоту геокодера Google",
    "REQUEST_DENIED": "Геокодер Google відхилив запит (перевірте ключ і його обмеження)",
    "INVALID_REQUEST": "Геокодер Google не прийняв запит",
    "UNKNOWN_ERROR": "Тимчасова помилка геокодера Google",
}


def distance_km(a: Coordinate, b: Coordinate) -> float:
    d_lat = math.radians(b.lat - a.lat)
    d_lng = math.radians(b.lng - a.lng)
    h = (
        math.sin(d_lat / 2) ** 2
        + math.cos(math.radians(a.lat)) * math.cos(math.radians(b.lat)) * math.sin(d_lng / 2) ** 2
    )
    return 2 * 6371.0088 * math.asin(math.sqrt(h))


def bounds_around(lat: float, lng: float, radius_km: float = BOUNDS_RADIUS_KM) -> str:
    d_lat = radius_km / KM_PER_DEGREE
    d_lng = radius_km / (KM_PER_DEGREE * math.cos(math.radians(lat)))
    return f"{lat - d_lat:.6f},{lng - d_lng:.6f}|{lat + d_lat:.6f},{lng + d_lng:.6f}"


class GeocodeCacheStore(Protocol):
    def get(self, key: str) -> tuple[bool, Coordinate | None]: ...

    def put(self, key: str, value: Coordinate | None) -> None: ...


class DbGeocodeCache:

    def __init__(
        self,
        session_factory: sessionmaker[Session],
        ttl_days: int = DEFAULT_TTL_DAYS,
        not_found_ttl_days: int = DEFAULT_NOT_FOUND_TTL_DAYS,
        now: Callable[[], dt.datetime] = lambda: dt.datetime.now(dt.UTC),
    ) -> None:
        self._session_factory = session_factory
        self._ttl_days = ttl_days
        self._not_found_ttl_days = not_found_ttl_days
        self._now = now

    def get(self, key: str) -> tuple[bool, Coordinate | None]:
        with self._session_factory() as db:
            row = db.get(GeocodeCache, key)
        if row is None or is_expired(row, self._now(), self._ttl_days, self._not_found_ttl_days):
            return False, None
        has_point = row.lat is not None and row.lng is not None
        return True, Coordinate(row.lat, row.lng) if has_point else None

    def put(self, key: str, value: Coordinate | None) -> None:
        with self._session_factory() as db:
            db.merge(
                GeocodeCache(
                    address_key=key,
                    lat=value.lat if value else None,
                    lng=value.lng if value else None,
                    cached_at=self._now(),
                )
            )
            db.commit()


class DailyBudget:

    def __init__(self, limit: int, today: Callable[[], dt.date]) -> None:
        self._limit = limit
        self._today = today
        self._lock = threading.Lock()
        self._day: dt.date | None = None
        self._count = 0

    @property
    def used(self) -> int:
        with self._lock:
            return self._count if self._day == self._today() else 0

    def take(self) -> None:
        with self._lock:
            today = self._today()
            if self._day != today:
                self._day, self._count = today, 0
            if self._count >= self._limit:
                raise GeocodingUnavailable(
                    "Перевищено денний ліміт геокодування", code="geocodeDailyLimit"
                )
            self._count += 1


class GoogleGeocoder:
    def __init__(
        self,
        api_key: str,
        cache: GeocodeCacheStore,
        client: httpx.Client | None = None,
        bounds_provider: Callable[[], str | None] | None = None,
        budget: DailyBudget | None = None,
        depot_provider: Callable[[], Coordinate | None] | None = None,
        max_distance_km: float = DEFAULT_MAX_DISTANCE_KM,
    ) -> None:
        self._api_key = api_key
        self._cache = cache
        self._client = client or httpx.Client(timeout=REQUEST_TIMEOUT_SECONDS)
        self._bounds_provider = bounds_provider
        self._budget = budget
        self._depot_provider = depot_provider
        self._max_distance_km = max_distance_km
        self._approximate: set[str] = set()
        self._imprecise: set[str] = set()

    def geocode(self, address: str, city: str) -> Coordinate | None:
        return self.geocode_detailed(address, city).coordinate

    def geocode_detailed(self, address: str, city: str, bounded: bool = True) -> GeocodeResult:
        key = f"{address} | {city}".casefold().strip()[:MAX_KEY_LENGTH]
        found, cached = self._cache.get(key)
        if found:
            return GeocodeResult(
                cached,
                cached is not None and key in self._approximate,
                cached is None and key in self._imprecise,
            )
        if self._budget is not None:
            self._budget.take()
        result = self._request(address, city, bounded)
        self._cache.put(key, result.coordinate)
        for flag, marked in (
            (self._approximate, result.approximate),
            (self._imprecise, result.imprecise),
        ):
            if marked:
                flag.add(key)
            else:
                flag.discard(key)
        return result

    def _request(self, address: str, city: str, bounded: bool) -> GeocodeResult:
        params = {
            "address": f"{address}, {city}",
            "components": f"country:{COUNTRY}",
            "language": "uk",
            "region": "ua",
            "key": self._api_key,
        }
        bounds = self._bounds_provider() if bounded and self._bounds_provider else None
        if bounds:
            params["bounds"] = bounds
        try:
            response = self._client.get(GEOCODE_URL, params=params)
        except httpx.TimeoutException as error:
            logger.warning("Геокодер Google: час очікування вичерпано (%s)", type(error).__name__)
            raise GeocodingUnavailable("Геокодер Google не відповів вчасно") from None
        except httpx.HTTPError as error:
            logger.warning("Геокодер Google: мережева помилка (%s)", type(error).__name__)
            raise GeocodingUnavailable("Немає зв'язку з геокодером Google") from None
        if response.status_code >= 400:
            logger.warning("Геокодер Google: HTTP %s", response.status_code)
            raise GeocodingUnavailable(
                f"Геокодер Google повернув помилку (HTTP {response.status_code})"
            )
        try:
            body = response.json()
        except ValueError:
            raise GeocodingUnavailable("Геокодер Google повернув неправильну відповідь") from None
        status = body.get("status")
        if status == "ZERO_RESULTS":
            return GeocodeResult(None)
        if status != "OK" or not body.get("results"):
            logger.warning("Геокодер Google: статус %s", status)
            raise GeocodingUnavailable(STATUS_MESSAGES.get(status, "Геокодер Google недоступний"))
        return self._classify(body["results"][0], check_distance=bounded)

    def _classify(self, first: dict[str, Any], check_distance: bool) -> GeocodeResult:
        types = set(first.get("types", []))
        if types.isdisjoint(ADDRESS_TYPES):
            return GeocodeResult(None)
        location = first["geometry"]["location"]
        point = Coordinate(float(location["lat"]), float(location["lng"]))
        location_type = first["geometry"].get("location_type")
        has_number = any(
            "street_number" in component.get("types", [])
            for component in first.get("address_components", [])
        )
        depot = self._depot_provider() if check_distance and self._depot_provider else None
        too_far = depot is not None and distance_km(depot, point) > self._max_distance_km
        if too_far or (check_distance and location_type == "APPROXIMATE" and not has_number):
            return GeocodeResult(None, imprecise=True)
        inexact = (
            types.isdisjoint(BUILDING_TYPES) or location_type == "APPROXIMATE" or not has_number
        )
        return GeocodeResult(point, inexact)
