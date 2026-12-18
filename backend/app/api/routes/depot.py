from typing import Annotated

from fastapi import APIRouter, Depends

from app.api.deps import DbSession, require_role
from app.integrations.geocoding.base import Geocoder
from app.integrations.geocoding.factory import get_geocoder
from app.integrations.routing.osm_graph import GraphStore, get_store
from app.schemas.depot import DepotInfoOut, DepotUpdate
from app.schemas.parcel import CoordinateOut
from app.services import depot_service
from app.services.depot_service import DepotInfo

router = APIRouter(
    prefix="/depot", tags=["Сортувальний центр"], dependencies=[Depends(require_role("dispatcher"))]
)

GeocoderDep = Annotated[Geocoder, Depends(get_geocoder)]
StoreDep = Annotated[GraphStore, Depends(get_store)]


def _out(info: DepotInfo) -> DepotInfoOut:
    depot = info.depot
    if depot is None:
        return DepotInfoOut(configured=False)
    return DepotInfoOut(
        configured=True,
        name=depot.name,
        address=depot.address,
        coordinate=CoordinateOut(lat=depot.lat, lng=depot.lng),
        graph_status=info.graph_status,
        graph_error=info.graph_error,
    )


@router.get(
    "",
    response_model=DepotInfoOut,
    response_model_exclude_none=True,
    summary="Поточний сортувальний центр і стан графа доріг (`configured: false` — без адреси)",
)
def get_depot(db: DbSession, store: StoreDep) -> DepotInfoOut:
    return _out(depot_service.get_depot_info(db, store))


@router.put(
    "",
    response_model=DepotInfoOut,
    response_model_exclude_none=True,
    summary="Змінити сортувальний центр (створює новий запис; граф доріг оновлюється у фоні)",
)
def update_depot(
    body: DepotUpdate, db: DbSession, geocoder: GeocoderDep, store: StoreDep
) -> DepotInfoOut:
    return _out(depot_service.update_depot(db, geocoder, store, body.name, body.address))
