import datetime as dt
from collections.abc import Sequence

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.db.models import Courier, CourierAvailability, CourierType, User


def list_active_with_accounts(db: Session) -> list[tuple[Courier, User | None]]:
    stmt = (
        select(Courier, User)
        .outerjoin(User, (User.courier_id == Courier.id) & User.is_active)
        .where(Courier.is_active)
        .order_by(Courier.id)
    )
    return [(row[0], row[1]) for row in db.execute(stmt)]


def get_active(db: Session, courier_id: int) -> Courier | None:
    courier = db.get(Courier, courier_id)
    return courier if courier is not None and courier.is_active else None


def get_active_many(db: Session, courier_ids: Sequence[int]) -> list[Courier]:
    stmt = select(Courier).where(Courier.id.in_(courier_ids), Courier.is_active)
    return list(db.scalars(stmt).all())


def get_active_by_phone(db: Session, phone: str) -> Courier | None:
    return db.scalars(select(Courier).where(Courier.phone == phone, Courier.is_active)).first()


def get_account(db: Session, courier_id: int) -> User | None:
    stmt = select(User).where(User.courier_id == courier_id, User.is_active)
    return db.scalars(stmt).first()


def add(db: Session, courier: Courier) -> Courier:
    db.add(courier)
    db.flush()
    return courier


def list_types(db: Session) -> list[CourierType]:
    speed_order = CourierType.speed_kmh
    return list(db.scalars(select(CourierType).order_by(speed_order)).all())


def get_type(db: Session, kind: str) -> CourierType | None:
    return db.get(CourierType, kind)


def available_ids(db: Session, date: dt.date) -> set[int]:
    stmt = select(CourierAvailability.courier_id).where(CourierAvailability.date == date)
    return set(db.scalars(stmt))


def set_available(db: Session, courier_ids: Sequence[int], date: dt.date, available: bool) -> None:
    if available:
        already = available_ids(db, date)
        db.add_all(
            CourierAvailability(courier_id=courier_id, date=date)
            for courier_id in courier_ids
            if courier_id not in already
        )
    else:
        db.execute(
            delete(CourierAvailability).where(
                CourierAvailability.date == date,
                CourierAvailability.courier_id.in_(list(courier_ids)),
            )
        )
