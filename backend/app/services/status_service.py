import datetime as dt
import logging
from dataclasses import dataclass

from sqlalchemy.orm import Session

from app.config import get_settings
from app.db.models import Courier, Depot, Parcel, Trip, User
from app.domain.clock import today_in
from app.domain.errors import ConflictError, ForbiddenError, NotFoundError
from app.domain.models import ParcelStatus
from app.domain.parcel_rules import ensure_status_change, validate_failure
from app.planning.interface import SHIFT_MINUTES, SHIFT_START_MINUTE
from app.repositories import courier_repository, parcel_repository, plan_repository

logger = logging.getLogger(__name__)

_EVENT_BY_STATUS = {
    ParcelStatus.DELIVERED: "delivered",
    ParcelStatus.FAILED: "failed",
    ParcelStatus.ASSIGNED: "reset",
}


@dataclass(frozen=True, slots=True)
class MyRoute:
    date: dt.date
    shift_start: dt.time
    shift_end: dt.time
    courier: Courier
    depot: Depot
    trips: list[Trip]
    parcels: dict[str, Parcel]


def _today() -> dt.date:
    return today_in(get_settings().timezone)


def _courier_of(db: Session, user: User) -> Courier:
    courier = courier_repository.get_active(db, user.courier_id) if user.courier_id else None
    if courier is None:
        raise ForbiddenError("Обліковий запис не пов'язаний з кур'єром")
    return courier


def _minute_to_time(minute: int) -> dt.time:
    return dt.time(minute // 60, minute % 60)


def get_my_route(db: Session, user: User) -> MyRoute:
    courier = _courier_of(db, user)
    today = _today()
    plan = plan_repository.get_by_date(db, today)
    depot = plan_repository.depot_of_plan(db, plan) if plan else plan_repository.get_depot(db)
    if depot is None:
        raise ConflictError("Не налаштовано сортувальний центр", code="noDepot")
    trips = plan_repository.trips_of_courier(db, plan.id, courier.id) if plan else []
    ids = [s.parcel_id for t in trips for s in t.stops]
    parcels = parcel_repository.get_many(db, ids) if ids else {}
    return MyRoute(
        date=today,
        shift_start=_minute_to_time(SHIFT_START_MINUTE),
        shift_end=_minute_to_time(SHIFT_START_MINUTE + SHIFT_MINUTES),
        courier=courier,
        depot=depot,
        trips=trips,
        parcels=parcels,
    )


def update_status(
    db: Session,
    user: User,
    parcel_id: str,
    target: ParcelStatus,
    reason: str | None,
    comment: str | None,
) -> Parcel:
    courier = _courier_of(db, user)
    parcel = parcel_repository.get(db, parcel_id)
    if parcel is None:
        raise NotFoundError("Посилку не знайдено")
    if not plan_repository.courier_owns_parcel(db, courier.id, parcel.id, parcel.delivery_date):
        raise ForbiddenError("Ця посилка не входить у ваші рейси")
    cleaned_reason, cleaned_comment = (
        validate_failure(reason, comment) if target is ParcelStatus.FAILED else (None, None)
    )
    if not ensure_status_change(ParcelStatus(parcel.status), target):
        return parcel
    parcel.status = target.value
    parcel.failure_reason = cleaned_reason
    parcel.failure_comment = cleaned_comment
    parcel.status_changed_at = dt.datetime.now(dt.UTC)
    parcel_repository.add_event(
        db,
        parcel.id,
        _EVENT_BY_STATUS[target],
        reason=cleaned_reason,
        comment=cleaned_comment,
        user_id=user.id,
    )
    db.commit()
    logger.info("Статус посилки id=%s → %s (кур'єр id=%s)", parcel.id, target.value, courier.id)
    return parcel
