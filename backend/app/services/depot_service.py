import logging
from dataclasses import dataclass

from sqlalchemy.orm import Session

from app.config import get_settings
from app.db.models import Depot
from app.domain.errors import ValidationError
from app.domain.models import Coordinate
from app.domain.validation import validate_address
from app.integrations.geocoding.base import Geocoder, lookup
from app.integrations.routing.osm_graph import FAILED, MISSING, UPDATING, GraphStore
from app.repositories import plan_repository
from app.services import matrix_service

logger = logging.getLogger(__name__)

DEFAULT_CITY = "Київ"
MAX_NAME_LENGTH = 120


@dataclass(frozen=True, slots=True)
class DepotInfo:
    depot: Depot | None
    graph_status: str | None
    graph_error: str | None


def _same_address(a: str | None, b: str) -> bool:
    return a is not None and " ".join(a.casefold().split()) == " ".join(b.casefold().split())


def _validate_name(name: str) -> str:
    cleaned = name.strip()
    if not cleaned or len(cleaned) > MAX_NAME_LENGTH:
        raise ValidationError(f"Назва має містити від 1 до {MAX_NAME_LENGTH} символів")
    return cleaned


def get_depot_info(db: Session, store: GraphStore) -> DepotInfo:
    depot = plan_repository.get_configured_depot(db)
    if depot is None:
        return DepotInfo(None, None, None)
    status, error = store.status() if get_settings().travel_time == "osm" else ("ready", None)
    return DepotInfo(depot, status, error)


def _ensure_graph(depot: Depot, store: GraphStore) -> None:
    if get_settings().travel_time != "osm":
        return
    status, _ = store.status()
    if status == UPDATING:
        return
    if store.is_far_from(depot.lat, depot.lng):
        logger.info("Центр далеко від графа доріг — запускаю оновлення у фоні")
        store.start_update(depot.lat, depot.lng)
    elif status in (FAILED, MISSING):
        store.clear_error()


def update_depot(
    db: Session, geocoder: Geocoder, store: GraphStore, name: str, address: str
) -> DepotInfo:
    name = _validate_name(name)
    address = validate_address(address)
    coordinate: Coordinate | None = lookup(
        geocoder, address, DEFAULT_CITY, bounded=False
    ).coordinate
    if coordinate is None:
        raise ValidationError(
            "Не вдалося знайти координати цієї адреси. Перевірте адресу",
            code="depotAddressNotFound",
        )
    current = plan_repository.get_depot(db)
    if current is not None and _same_address(current.address, address) and current.name == name:
        depot = current
    else:
        depot = Depot(name=name, address=address, lat=coordinate.lat, lng=coordinate.lng)
        db.add(depot)
        db.commit()
        matrix_service.schedule_all()
    _ensure_graph(depot, store)
    return get_depot_info(db, store)
