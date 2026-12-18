import datetime as dt
import logging
from dataclasses import dataclass

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.config import get_settings
from app.db.models import Courier, User
from app.domain.accounts import AccountStatus, account_status
from app.domain.clock import today_in
from app.domain.errors import ConflictError, NotFoundError, ValidationError
from app.domain.passwords import generate_temp_password
from app.domain.phones import normalize_phone
from app.repositories import courier_repository
from app.services import account_service
from app.services.security import hash_password

logger = logging.getLogger(__name__)

DUPLICATE_PHONE = "Кур'єр з таким номером уже існує"
MAX_NAME_LENGTH = 120


@dataclass(frozen=True, slots=True)
class CourierView:
    courier: Courier
    available: bool
    account_status: AccountStatus


@dataclass(frozen=True, slots=True)
class CreatedCourier:
    view: CourierView
    login: str
    temporary_password: str


@dataclass(frozen=True, slots=True)
class CourierChanges:
    full_name: str | None = None
    phone: str | None = None
    type: str | None = None


def _today() -> dt.date:
    return today_in(get_settings().timezone)


def _view(courier: Courier, user: User | None, available: bool = False) -> CourierView:
    now = dt.datetime.now(dt.UTC)
    status = (
        account_status(user.must_change_password, user.temp_password_expires_at, now)
        if user is not None
        else AccountStatus.ACTIVE
    )
    return CourierView(courier, available, status)


def _require_courier(db: Session, courier_id: int) -> Courier:
    courier = courier_repository.get_active(db, courier_id)
    if courier is None:
        raise NotFoundError("Кур'єра не знайдено")
    return courier


def _require_type(db: Session, kind: str) -> None:
    if courier_repository.get_type(db, kind) is None:
        raise ValidationError("Невідомий тип кур'єра")


def _clean_name(name: str) -> str:
    cleaned = name.strip()
    if not cleaned or len(cleaned) > MAX_NAME_LENGTH:
        raise ValidationError(f"Ім'я має містити від 1 до {MAX_NAME_LENGTH} символів")
    return cleaned


def _ensure_phone_free(db: Session, phone: str, except_id: int | None = None) -> None:
    existing = courier_repository.get_active_by_phone(db, phone)
    if existing is not None and existing.id != except_id:
        raise ConflictError(DUPLICATE_PHONE)


def list_couriers(db: Session, date: dt.date | None = None) -> list[CourierView]:
    available = courier_repository.available_ids(db, date or _today())
    rows = courier_repository.list_active_with_accounts(db)
    return [_view(courier, user, courier.id in available) for courier, user in rows]


def create_courier(db: Session, full_name: str, phone: str, kind: str) -> CreatedCourier:
    name = _clean_name(full_name)
    normalized = normalize_phone(phone)
    _require_type(db, kind)
    _ensure_phone_free(db, normalized)
    password = generate_temp_password()
    try:
        courier = courier_repository.add(db, Courier(full_name=name, phone=normalized, type=kind))
        user = account_service.create_courier_account(db, courier, password, temporary=True)
        db.commit()
    except IntegrityError as error:
        db.rollback()
        raise ConflictError(DUPLICATE_PHONE) from error
    logger.info("Додано кур'єра id=%s type=%s", courier.id, kind)
    return CreatedCourier(_view(courier, user), login=normalized, temporary_password=password)


def update_courier(db: Session, courier_id: int, changes: CourierChanges) -> CourierView:
    courier = _require_courier(db, courier_id)
    user = courier_repository.get_account(db, courier_id)
    if changes.full_name is not None:
        courier.full_name = _clean_name(changes.full_name)
        if user is not None:
            user.full_name = courier.full_name
    if changes.type is not None:
        _require_type(db, changes.type)
        courier.type = changes.type
    if changes.phone is not None:
        phone = normalize_phone(changes.phone)
        _ensure_phone_free(db, phone, except_id=courier_id)
        courier.phone = phone
        if user is not None:
            user.phone = phone
    try:
        db.commit()
    except IntegrityError as error:
        db.rollback()
        raise ConflictError(DUPLICATE_PHONE) from error
    return _view(courier, user, courier.id in courier_repository.available_ids(db, _today()))


def set_availability(
    db: Session, date: dt.date, courier_ids: list[int], available: bool
) -> list[CourierView]:
    if date < _today():
        raise ValidationError("Доступність можна змінювати лише від сьогодні", code="dateInPast")
    unique_ids = sorted(set(courier_ids))
    couriers = courier_repository.get_active_many(db, unique_ids)
    missing = set(unique_ids) - {c.id for c in couriers}
    if missing:
        raise NotFoundError(f"Кур'єрів не знайдено: {', '.join(map(str, sorted(missing)))}")
    courier_repository.set_available(db, unique_ids, date, available)
    db.commit()
    accounts = dict(courier_repository.list_active_with_accounts(db))
    marked = courier_repository.available_ids(db, date)
    return [_view(courier, accounts.get(courier), courier.id in marked) for courier in couriers]


def reset_password(db: Session, courier_id: int) -> tuple[str, str]:
    courier = _require_courier(db, courier_id)
    user = courier_repository.get_account(db, courier_id)
    if user is None:
        raise NotFoundError("Обліковий запис кур'єра не знайдено")
    password = generate_temp_password()
    user.password_hash = hash_password(password)
    user.must_change_password = True
    user.temp_password_expires_at = dt.datetime.now(dt.UTC) + account_service.TEMP_PASSWORD_TTL
    user.token_version += 1
    db.commit()
    logger.info("Пароль кур'єра скинуто: id=%s", courier.id)
    return user.phone or courier.phone, password


def delete_courier(db: Session, courier_id: int) -> None:
    courier = _require_courier(db, courier_id)
    courier.is_active = False
    user = courier_repository.get_account(db, courier_id)
    if user is not None:
        user.is_active = False
        user.token_version += 1
    db.commit()
    logger.info("Кур'єра видалено (м'яко): id=%s", courier_id)
