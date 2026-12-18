import datetime as dt
import logging
import time
from dataclasses import dataclass

from sqlalchemy.orm import Session

from app.config import get_settings
from app.db.models import (
    Courier,
    CourierType,
    Depot,
    Parcel,
    Plan,
    PlanUnassigned,
    Trip,
    TripStop,
    User,
)
from app.domain.clock import today_in
from app.domain.errors import ConflictError, NotFoundError
from app.domain.models import Coordinate, CourierKind, ParcelStatus, Priority
from app.integrations.routing.factory import get_travel_time
from app.planning.evaluation import PlanMetrics, evaluate_plan
from app.planning.factory import get_planner
from app.planning.interface import (
    PlannedRoute,
    PlanningCourier,
    PlanningParcel,
    PlanningRequest,
    PlanResult,
    TypeParams,
)
from app.repositories import parcel_repository, plan_repository
from app.services import matrix_service

logger = logging.getLogger(__name__)

DEFAULT_COST_WEIGHT = 0.5
IN_PROGRESS_STATUSES = (ParcelStatus.DELIVERED.value, ParcelStatus.FAILED.value)


@dataclass(frozen=True, slots=True)
class PlanView:
    plan: Plan
    depot: Depot


DEPOT_NOT_CONFIGURED_MESSAGE = (
    "Вкажіть адресу сортувального центру на сторінці «Кур'єри», щоб розрахувати план"
)


def _today() -> dt.date:
    return today_in(get_settings().timezone)


def _require_depot(db: Session, plan: Plan | None = None) -> Depot:
    depot = plan_repository.depot_of_plan(db, plan) if plan else plan_repository.get_depot(db)
    if depot is None:
        raise ConflictError("Не налаштовано сортувальний центр", code="noDepot")
    return depot


def get_plan(db: Session, date: dt.date) -> PlanView:
    plan = plan_repository.get_by_date(db, date)
    if plan is None:
        raise NotFoundError("План на цю дату ще не розраховано", code="planNotFound")
    return PlanView(plan, _require_depot(db, plan))


def get_plan_by_id(db: Session, plan_id: int) -> PlanView:
    plan = plan_repository.get(db, plan_id)
    if plan is None:
        raise NotFoundError("План не знайдено", code="planNotFound")
    return PlanView(plan, _require_depot(db, plan))


def _type_params(row: CourierType) -> TypeParams:
    return TypeParams(
        kind=CourierKind(row.type),
        speed_kmh=row.speed_kmh,
        max_parcel_weight_kg=row.max_parcel_weight_kg,
        max_parcel_length_cm=row.max_parcel_length_cm,
        max_parcel_width_cm=row.max_parcel_width_cm,
        max_parcel_height_cm=row.max_parcel_height_cm,
        trip_max_weight_kg=row.trip_max_weight_kg,
        trip_max_volume_l=row.trip_max_volume_l,
        max_leg_minutes=row.max_leg_minutes,
        load_minutes=row.load_minutes,
        service_minutes=row.service_minutes,
        detour_factor=row.detour_factor,
        cost_per_courier=row.cost_per_courier,
        cost_per_hour=row.cost_per_hour,
    )


def _planning_parcel(parcel: Parcel) -> PlanningParcel:
    has_point = parcel.lat is not None and parcel.lng is not None
    return PlanningParcel(
        id=parcel.id,
        coordinate=Coordinate(parcel.lat, parcel.lng) if has_point else None,
        weight_kg=parcel.weight_kg,
        length_cm=parcel.length_cm,
        width_cm=parcel.width_cm,
        height_cm=parcel.height_cm,
        priority=Priority(parcel.priority),
    )


def _ensure_can_calculate(db: Session, date: dt.date, existing: Plan | None) -> None:
    if date < _today():
        raise ConflictError("Розрахунок плану на минулу дату неможливий", code="planDateInPast")
    if existing is None:
        return
    started = [
        p
        for p in plan_repository.parcels_of_plan(db, existing.id)
        if p.status in IN_PROGRESS_STATUSES
    ]
    if started:
        raise ConflictError(
            "План уже виконується: кур'єри почали доставку. Перерахунок неможливий",
            code="planInProgress",
        )


def _reset_old_plan(db: Session, user: User, existing: Plan) -> None:
    assigned = [
        p for p in plan_repository.parcels_of_plan(db, existing.id) if p.status == "assigned"
    ]
    for parcel in assigned:
        parcel.status = ParcelStatus.NEW.value
    plan_repository.add_events(db, [p.id for p in assigned], "reset", user.id)
    plan_repository.delete_plan(db, existing)


def _minute_to_time(minute: int) -> dt.time:
    return dt.time(minute // 60, minute % 60)


def _trips_of(route: PlannedRoute, depot_id: int) -> list[Trip]:
    return [
        Trip(
            courier_id=route.courier_id,
            depot_id=depot_id,
            number=trip.number,
            start_time=_minute_to_time(trip.start_minute),
            end_time=_minute_to_time(trip.end_minute),
            stops=[TripStop(parcel_id=s.parcel_id, stop_order=s.order) for s in trip.stops],
        )
        for trip in route.trips
    ]


METRICS_TOLERANCE = 0.01


def check_metrics(result: PlanResult, metrics: PlanMetrics) -> None:
    pairs = (
        ("C", result.reported_cost, metrics.total_cost),
        ("T", result.reported_avg_delivery_minutes, metrics.avg_delivery_minutes),
    )
    for name, own, evaluated in pairs:
        if own is None:
            continue
        gap = abs(own - evaluated) / max(abs(evaluated), 1e-9) if evaluated else abs(own)
        logger.info("Показник %s: алгоритм %.2f, evaluate_plan %.2f", name, own, evaluated)
        if gap > METRICS_TOLERANCE:
            logger.warning(
                "Показник %s розходиться: алгоритм %.2f, evaluate_plan %.2f (%.1f %%)",
                name,
                own,
                evaluated,
                gap * 100,
            )


def _build_plan(
    date: dt.date,
    result: PlanResult,
    available: int,
    request: PlanningRequest,
    metrics: PlanMetrics,
    depot_id: int,
) -> Plan:
    shortage = result.shortage
    used = result.couriers_used
    return Plan(
        delivery_date=date,
        algorithm=result.algorithm,
        couriers_used_walk=used.get(CourierKind.WALK, 0),
        couriers_used_bike=used.get(CourierKind.BIKE, 0),
        couriers_used_car=used.get(CourierKind.CAR, 0),
        available_count=available,
        total_trip_minutes=result.total_trip_minutes,
        cost_weight=request.cost_weight,
        time_weight=request.time_weight,
        total_cost=round(metrics.total_cost, 2),
        avg_delivery_minutes=round(metrics.avg_delivery_minutes, 1),
        shortage_walk=shortage.get(CourierKind.WALK, 0) if shortage else None,
        shortage_bike=shortage.get(CourierKind.BIKE, 0) if shortage else None,
        shortage_car=shortage.get(CourierKind.CAR, 0) if shortage else None,
        trips=[trip for route in result.routes for trip in _trips_of(route, depot_id)],
        unassigned=[
            PlanUnassigned(parcel_id=u.parcel_id, reason=u.reason.value) for u in result.unassigned
        ],
    )


def _planning_request(
    db: Session,
    parcels: list[Parcel],
    couriers: list[Courier],
    depot: Depot,
    cost_weight: float,
) -> PlanningRequest:
    params = {CourierKind(r.type): _type_params(r) for r in plan_repository.list_type_rows(db)}
    return PlanningRequest(
        parcels=[_planning_parcel(p) for p in parcels],
        couriers=[PlanningCourier(c.id, CourierKind(c.type)) for c in couriers],
        type_params=params,
        depot=Coordinate(depot.lat, depot.lng),
        travel_time=get_travel_time(params, Coordinate(depot.lat, depot.lng)),
        cost_weight=cost_weight,
        time_weight=round(1 - cost_weight, 2),
    )


def calculate_plan(
    db: Session, user: User, date: dt.date, cost_weight: float = DEFAULT_COST_WEIGHT
) -> PlanView:
    depot = plan_repository.get_configured_depot(db)
    if depot is None:
        raise ConflictError(DEPOT_NOT_CONFIGURED_MESSAGE, code="depotNotConfigured")
    existing = plan_repository.get_by_date(db, date)
    _ensure_can_calculate(db, date, existing)
    if existing is not None:
        _reset_old_plan(db, user, existing)
    parcels = [p for p in parcel_repository.list_by_date(db, date) if p.status == "new"]
    if not parcels:
        db.rollback()
        raise ConflictError("Додайте посилки на цю дату", code="noParcels")
    couriers = plan_repository.list_available_couriers(db, date)
    if not couriers:
        db.rollback()
        raise ConflictError("Позначте доступних кур'єрів", code="noAvailableCouriers")
    started = time.perf_counter()
    waited = matrix_service.wait_if_running(date)
    if waited >= 0.05:
        logger.info("Розрахунок плану чекав фонових матриць %.2f с", waited)
    try:
        request = _planning_request(db, parcels, couriers, depot, cost_weight)
    except ConflictError:
        db.rollback()
        raise
    result = get_planner(get_settings().planner).plan(request)
    metrics = evaluate_plan(request, result.routes)
    check_metrics(result, metrics)
    plan = plan_repository.add_plan(
        db, _build_plan(date, result, len(couriers), request, metrics, depot.id)
    )
    in_plan = {s.parcel_id for trip in plan.trips for s in trip.stops}
    for parcel in parcels:
        if parcel.id in in_plan:
            parcel.status = ParcelStatus.ASSIGNED.value
    plan_repository.add_events(db, sorted(in_plan), "assigned", user.id)
    db.commit()
    matrix_service.schedule_paths(plan.id)
    logger.info(
        "План на %s: посилок=%d, кур'єрів=%d, час=%.2f с",
        date,
        len(parcels),
        len(couriers),
        time.perf_counter() - started,
    )
    return PlanView(plan, depot)
