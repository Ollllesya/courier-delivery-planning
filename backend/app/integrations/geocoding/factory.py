from functools import lru_cache

from app.config import get_settings
from app.db.session import get_session_factory
from app.domain.clock import today_in
from app.domain.errors import ConflictError
from app.domain.models import Coordinate
from app.integrations.geocoding.base import Geocoder
from app.integrations.geocoding.google_geocoder import (
    DailyBudget,
    DbGeocodeCache,
    GoogleGeocoder,
    bounds_around,
)
from app.integrations.geocoding.mock_geocoder import MockGeocoder
from app.repositories.plan_repository import get_configured_depot


def depot_bounds() -> str | None:
    with get_session_factory()() as db:
        depot = get_configured_depot(db)
    return bounds_around(depot.lat, depot.lng) if depot else None


def depot_point() -> Coordinate | None:
    with get_session_factory()() as db:
        depot = get_configured_depot(db)
    return Coordinate(depot.lat, depot.lng) if depot else None


@lru_cache
def get_geocoder() -> Geocoder:
    settings = get_settings()
    if settings.geocoder == "mock":
        return MockGeocoder()
    if settings.geocoder == "google":
        if not settings.google_maps_api_key:
            raise ConflictError(
                "Геокодер Google вимкнено: не задано GOOGLE_MAPS_API_KEY",
                code="googleNotConfigured",
            )
        cache = DbGeocodeCache(
            get_session_factory(),
            settings.geocode_cache_ttl_days,
            settings.geocode_cache_not_found_ttl_days,
        )
        budget = DailyBudget(settings.geocode_daily_limit, lambda: today_in(settings.timezone))
        return GoogleGeocoder(
            settings.google_maps_api_key,
            cache,
            bounds_provider=depot_bounds,
            budget=budget,
            depot_provider=depot_point,
            max_distance_km=settings.geocode_max_distance_km,
        )
    raise ConflictError(f"Невідомий геокодер «{settings.geocoder}»", code="unknownGeocoder")
