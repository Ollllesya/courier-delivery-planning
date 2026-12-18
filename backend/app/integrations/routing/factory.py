from collections.abc import Mapping

from app.config import get_settings
from app.domain.errors import ConflictError
from app.domain.models import Coordinate, CourierKind
from app.integrations.routing.matrix_cache import get_matrix_cache
from app.integrations.routing.osm_graph import get_store
from app.integrations.routing.osm_travel_time import OsmnxTravelTime
from app.planning.interface import TypeParams, haversine_provider
from app.planning.travel_time import TravelTimeProvider


def get_travel_time(
    params: Mapping[CourierKind, TypeParams], depot: Coordinate | None = None
) -> TravelTimeProvider:
    settings = get_settings()
    if settings.travel_time == "osm":
        lat, lng = (depot.lat, depot.lng) if depot else (None, None)
        bundle = get_store().require_ready(lat, lng)
        return OsmnxTravelTime(bundle, params, settings.osm_max_snap_m, get_matrix_cache())
    if settings.travel_time == "haversine":
        return haversine_provider(params)
    raise ConflictError(
        f"Невідомий спосіб розрахунку часу переїзду «{settings.travel_time}»",
        code="unknownTravelTime",
    )
