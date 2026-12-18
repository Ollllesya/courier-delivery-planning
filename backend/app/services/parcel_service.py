import datetime as dt
import logging
from dataclasses import dataclass

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.config import get_settings
from app.db.models import Parcel, User
from app.domain.clock import today_in
from app.domain.errors import ConflictError, NotFoundError, ValidationError
from app.domain.models import Coordinate, ParcelSize, ParcelStatus, Priority
from app.domain.parcel_rules import (
    ensure_deletable,
    ensure_editable,
    validate_parcel_id,
    validate_reschedule,
)
from app.domain.validation import (
    MAX_PARCEL_DIMENSION_CM,
    MAX_PARCEL_WEIGHT_KG,
    validate_address,
    validate_city,
    validate_parcel_size,
    validate_positive_number,
)
from app.integrations.geocoding.base import Geocoder, GeocodingUnavailable, lookup
from app.repositories import parcel_repository, plan_repository
from app.services import matrix_service

logger = logging.getLogger(__name__)

DEFAULT_CITY = "Київ"


@dataclass(frozen=True, slots=True)
class NewParcel:
    date: dt.date
    address: str
    size: ParcelSize
    id: str | None = None
    city: str = DEFAULT_CITY
    priority: Priority = Priority.MEDIUM


@dataclass(frozen=True, slots=True)
class ParcelChanges:
    address: str | None = None
    city: str | None = None
    size: ParcelSize | None = None
    priority: Priority | None = None


def _today() -> dt.date:
    return today_in(get_settings().timezone)


def _require(db: Session, parcel_id: str) -> Parcel:
    parcel = parcel_repository.get(db, parcel_id)
    if parcel is None:
        raise NotFoundError("Посилку не знайдено")
    return parcel


APPROXIMATE_WARNING = "Адресу знайдено неточно — перевірте"
NOT_FOUND_WARNING = "Адресу не знайдено — посилку додано без координат, у план не ввійде"
IMPRECISE_WARNING = (
    "Адресу не вдалося визначити точно — виправте адресу (вкажіть вулицю й номер будинку)"
)
WARNING_CODES = {
    APPROXIMATE_WARNING: "addressApproximate",
    NOT_FOUND_WARNING: "addressNotFound",
    IMPRECISE_WARNING: "addressNotFound",
}


def warning_code(message: str) -> str:
    return WARNING_CODES.get(message, "geocodingUnavailable")


@dataclass(frozen=True, slots=True)
class ParcelResult:
    parcel: Parcel
    warnings: list[str]


def geocode_with_warnings(
    geocoder: Geocoder, address: str, city: str
) -> tuple[Coordinate | None, list[str]]:
    try:
        found = lookup(geocoder, address, city)
    except GeocodingUnavailable as error:
        return None, [f"Не вдалося визначити координати: {error.message}"]
    if found.coordinate is None:
        return None, [IMPRECISE_WARNING if found.imprecise else NOT_FOUND_WARNING]
    return found.coordinate, [APPROXIMATE_WARNING] if found.approximate else []


def build_parcel(parcel_id: str, data: NewParcel, geocoder: Geocoder) -> tuple[Parcel, list[str]]:
    address = validate_address(data.address)
    city = validate_city(data.city)
    validate_parcel_size(data.size)
    coordinate, warnings = geocode_with_warnings(geocoder, address, city)
    parcel = Parcel(
        id=parcel_id,
        delivery_date=data.date,
        address=address,
        city=city,
        lat=coordinate.lat if coordinate else None,
        lng=coordinate.lng if coordinate else None,
        weight_kg=data.size.weight_kg,
        length_cm=data.size.length_cm,
        width_cm=data.size.width_cm,
        height_cm=data.size.height_cm,
        priority=data.priority.value,
        status=ParcelStatus.NEW.value,
    )
    return parcel, warnings


def check_fields(address: str, size: ParcelSize) -> list[tuple[str, str]]:
    checks = (
        ("address", lambda: validate_address(address)),
        (
            "weightKg",
            lambda: validate_positive_number("Вага", size.weight_kg, MAX_PARCEL_WEIGHT_KG),
        ),
        (
            "length",
            lambda: validate_positive_number("Довжина", size.length_cm, MAX_PARCEL_DIMENSION_CM),
        ),
        (
            "width",
            lambda: validate_positive_number("Ширина", size.width_cm, MAX_PARCEL_DIMENSION_CM),
        ),
        (
            "height",
            lambda: validate_positive_number("Висота", size.height_cm, MAX_PARCEL_DIMENSION_CM),
        ),
    )
    issues: list[tuple[str, str]] = []
    for field, check in checks:
        try:
            check()
        except ValidationError as error:
            issues.append((field, error.message))
    return issues


def get_parcel(db: Session, parcel_id: str) -> Parcel:
    return _require(db, parcel_id)


def list_parcels(db: Session, date: dt.date) -> list[Parcel]:
    return parcel_repository.list_by_date(db, date)


def create_parcel(db: Session, geocoder: Geocoder, user: User, data: NewParcel) -> ParcelResult:
    if data.id is not None:
        parcel_id = validate_parcel_id(data.id)
        if parcel_repository.get(db, parcel_id) is not None:
            raise ConflictError("Посилка з таким номером уже існує")
    else:
        parcel_id = str(parcel_repository.next_number(db))
    parcel, warnings = build_parcel(parcel_id, data, geocoder)
    try:
        parcel_repository.add(db, parcel)
        parcel_repository.add_event(
            db, parcel.id, "created", to_date=parcel.delivery_date, user_id=user.id
        )
        db.commit()
    except IntegrityError as error:
        db.rollback()
        raise ConflictError("Посилка з таким номером уже існує") from error
    matrix_service.schedule(parcel.delivery_date)
    logger.info("Додано посилку id=%s на %s", parcel.id, parcel.delivery_date)
    return ParcelResult(parcel, warnings)


def update_parcel(
    db: Session, geocoder: Geocoder, parcel_id: str, changes: ParcelChanges
) -> ParcelResult:
    parcel = _require(db, parcel_id)
    ensure_editable(ParcelStatus(parcel.status))
    address = validate_address(changes.address) if changes.address is not None else parcel.address
    city = validate_city(changes.city) if changes.city is not None else parcel.city
    if changes.size is not None:
        validate_parcel_size(changes.size)
        parcel.weight_kg = changes.size.weight_kg
        parcel.length_cm = changes.size.length_cm
        parcel.width_cm = changes.size.width_cm
        parcel.height_cm = changes.size.height_cm
    if changes.priority is not None:
        parcel.priority = changes.priority.value
    warnings: list[str] = []
    if address != parcel.address or city != parcel.city:
        coordinate, warnings = geocode_with_warnings(geocoder, address, city)
        parcel.lat = coordinate.lat if coordinate else None
        parcel.lng = coordinate.lng if coordinate else None
        parcel.address, parcel.city = address, city
    db.commit()
    matrix_service.schedule(parcel.delivery_date)
    return ParcelResult(parcel, warnings)


def delete_parcel(db: Session, parcel_id: str) -> None:
    parcel = _require(db, parcel_id)
    ensure_deletable(ParcelStatus(parcel.status))
    delivery_date = parcel.delivery_date
    parcel_repository.delete_parcel(db, parcel)
    db.commit()
    matrix_service.schedule(delivery_date)
    logger.info("Видалено посилку id=%s", parcel_id)


def reschedule_parcel(db: Session, user: User, parcel_id: str, target: dt.date) -> Parcel:
    parcel = _require(db, parcel_id)
    status = ParcelStatus(parcel.status)
    validate_reschedule(status, parcel.delivery_date, target, _today())
    previous_date = parcel.delivery_date
    parcel_repository.add_event(
        db,
        parcel.id,
        "rescheduled",
        from_date=previous_date,
        to_date=target,
        reason=parcel.failure_reason,
        comment=parcel.failure_comment,
        user_id=user.id,
    )
    parcel_repository.remove_from_unassigned(db, parcel.id)
    plan_repository.detach_parcel(db, parcel.id)
    parcel.delivery_date = target
    parcel.status = ParcelStatus.NEW.value
    parcel.failure_reason = None
    parcel.failure_comment = None
    parcel.status_changed_at = dt.datetime.now(dt.UTC)
    db.commit()
    matrix_service.schedule(previous_date, target)
    logger.info("Посилку id=%s перенесено з %s на %s", parcel.id, previous_date, target)
    return parcel
