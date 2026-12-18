from typing import Annotated

from fastapi import APIRouter, Depends

from app.api.deps import DbSession, require_role
from app.api.routes.plans import path_out
from app.db.models import Parcel, User
from app.domain.models import ParcelStatus
from app.schemas.auth import CourierInfo
from app.schemas.me import (
    MyRouteOut,
    RouteParcelOut,
    RouteStopOut,
    RouteTripOut,
    StatusUpdate,
)
from app.schemas.parcel import CoordinateOut, DimensionsCm
from app.schemas.plan import DepotOut
from app.services import path_service, status_service
from app.services.status_service import MyRoute

CourierUser = Annotated[User, Depends(require_role("courier"))]

router = APIRouter(prefix="/me", tags=["Кур'єр"], dependencies=[Depends(require_role("courier"))])
status_router = APIRouter(
    prefix="/parcels", tags=["Кур'єр"], dependencies=[Depends(require_role("courier"))]
)

HHMM = "%H:%M"


def _parcel_out(parcel: Parcel) -> RouteParcelOut:
    has_point = parcel.lat is not None and parcel.lng is not None
    return RouteParcelOut(
        id=parcel.id,
        address=parcel.address,
        city=parcel.city,
        coordinate=CoordinateOut(lat=parcel.lat, lng=parcel.lng) if has_point else None,
        weight_kg=parcel.weight_kg,
        dimensions_cm=DimensionsCm(
            length=parcel.length_cm, width=parcel.width_cm, height=parcel.height_cm
        ),
        priority=parcel.priority,
        status=parcel.status,
        failure_reason=parcel.failure_reason,
        failure_comment=parcel.failure_comment,
    )


def _route_out(route: MyRoute) -> MyRouteOut:
    courier = route.courier
    plan_id = route.trips[0].plan_id if route.trips else 0
    paths = path_service.paths_for(route.trips, plan_id) if route.trips else {}
    trips = [
        RouteTripOut(
            id=trip.id,
            number=trip.number,
            path=path_out(paths.get(trip.id)),
            stops=[
                RouteStopOut(
                    id=stop.id,
                    order=stop.stop_order,
                    parcel=_parcel_out(route.parcels[stop.parcel_id]),
                )
                for stop in trip.stops
            ],
        )
        for trip in route.trips
    ]
    return MyRouteOut(
        date=route.date,
        shift_start=route.shift_start.strftime(HHMM),
        shift_end=route.shift_end.strftime(HHMM),
        courier=CourierInfo(
            id=courier.id,
            full_name=courier.full_name,
            phone=courier.phone,
            type=courier.type,
        ),
        depot=DepotOut(
            name=route.depot.name,
            coordinate=CoordinateOut(lat=route.depot.lat, lng=route.depot.lng),
        ),
        trips=trips,
    )


@router.get("/route", response_model=MyRouteOut, summary="Мій маршрут на сьогодні")
def my_route(db: DbSession, user: CourierUser) -> MyRouteOut:
    return _route_out(status_service.get_my_route(db, user))


@status_router.patch(
    "/{parcel_id}/status",
    response_model=RouteParcelOut,
    summary="Змінити статус своєї посилки (доставлено / не вдалося / виправлення)",
)
def update_status(
    parcel_id: str, body: StatusUpdate, db: DbSession, user: CourierUser
) -> RouteParcelOut:
    parcel = status_service.update_status(
        db, user, parcel_id, ParcelStatus(body.status), body.reason, body.comment
    )
    return _parcel_out(parcel)
