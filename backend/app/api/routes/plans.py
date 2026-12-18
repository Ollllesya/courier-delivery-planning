import datetime as dt
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Query, Response

from app.api.deps import DbSession, require_role
from app.db.models import Depot, Plan, Trip, User
from app.domain.models import Coordinate
from app.schemas.parcel import CoordinateOut
from app.schemas.plan import (
    DepotOut,
    KindCounts,
    PlanOut,
    PlanRequest,
    PlanStopOut,
    PlanTripOut,
    RouteOut,
    UnassignedOut,
)
from app.services import export_service, path_service, plan_service
from app.services.plan_service import PlanView

DispatcherUser = Annotated[User, Depends(require_role("dispatcher"))]

router = APIRouter(
    prefix="/plans", tags=["Плани"], dependencies=[Depends(require_role("dispatcher"))]
)


def _hhmm(value: dt.time) -> str:
    return value.strftime("%H:%M")


def path_out(path: list[Coordinate] | None) -> list[CoordinateOut] | None:
    if path is None:
        return None
    return [CoordinateOut(lat=point.lat, lng=point.lng) for point in path]


def _trip_out(trip: Trip, paths: dict[int, list[Coordinate] | None]) -> PlanTripOut:
    return PlanTripOut(
        number=trip.number,
        start=_hhmm(trip.start_time),
        end=_hhmm(trip.end_time),
        stops=[PlanStopOut(order=s.stop_order, parcel_id=s.parcel_id) for s in trip.stops],
        path=path_out(paths.get(trip.id)),
    )


def _routes_out(plan: Plan) -> list[RouteOut]:
    paths = path_service.paths_for(plan.trips, plan.id)
    by_courier: dict[int, list[Trip]] = {}
    for trip in sorted(plan.trips, key=lambda t: (t.courier_id, t.number)):
        by_courier.setdefault(trip.courier_id, []).append(trip)
    return [
        RouteOut(
            courier_id=courier_id,
            finish_time=_hhmm(max(t.end_time for t in trips)),
            trips=[_trip_out(t, paths) for t in trips],
        )
        for courier_id, trips in by_courier.items()
    ]


def _depot_out(depot: Depot) -> DepotOut:
    return DepotOut(name=depot.name, coordinate=CoordinateOut(lat=depot.lat, lng=depot.lng))


def plan_out(view: PlanView) -> PlanOut:
    plan = view.plan
    has_shortage = any(
        v is not None for v in (plan.shortage_walk, plan.shortage_bike, plan.shortage_car)
    )
    return PlanOut(
        id=plan.id,
        date=plan.delivery_date,
        created_at=plan.created_at,
        algorithm=plan.algorithm,
        depot=_depot_out(view.depot),
        couriers_used=KindCounts(
            walk=plan.couriers_used_walk, bike=plan.couriers_used_bike, car=plan.couriers_used_car
        ),
        available_count=plan.available_count,
        total_trip_minutes=plan.total_trip_minutes,
        cost_weight=plan.cost_weight,
        time_weight=plan.time_weight,
        total_cost=plan.total_cost,
        avg_delivery_minutes=plan.avg_delivery_minutes,
        routes=_routes_out(plan),
        unassigned=[
            UnassignedOut(parcel_id=u.parcel_id, reason=u.reason)
            for u in plan.unassigned
        ],
        shortage=KindCounts(
            walk=plan.shortage_walk or 0,
            bike=plan.shortage_bike or 0,
            car=plan.shortage_car or 0,
        )
        if has_shortage
        else None,
    )


@router.post("", response_model=PlanOut, summary="Розрахувати план на дату")
def calculate_plan(body: PlanRequest, db: DbSession, user: DispatcherUser) -> PlanOut:
    return plan_out(plan_service.calculate_plan(db, user, body.date, body.cost_weight))


@router.get("", response_model=PlanOut, summary="План на дату (404, якщо не розраховано)")
def get_plan(date: Annotated[dt.date, Query()], db: DbSession) -> PlanOut:
    return plan_out(plan_service.get_plan(db, date))


@router.get(
    "/{plan_id}/export",
    summary="Експорт плану у файл Excel (xlsx) або PDF",
    response_class=Response,
)
def export_plan(
    plan_id: int, db: DbSession, format: Annotated[Literal["xlsx", "pdf"], Query()] = "xlsx"
) -> Response:
    file = export_service.export_plan(db, plan_id, format)
    return Response(
        content=file.content,
        media_type=file.media_type,
        headers={"Content-Disposition": f'attachment; filename="{file.file_name}"'},
    )
