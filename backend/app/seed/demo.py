import datetime as dt
import json
from pathlib import Path
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.db.models import Courier, Parcel, ParcelEvent, User
from app.domain.clock import today_in
from app.repositories import courier_repository, parcel_repository
from app.services import account_service

SEED_DIR = Path(__file__).resolve().parent
DEMO_PASSWORD = "courier123"
FIRST_LOGIN_PHONE = "+380503880247"
FIRST_LOGIN_PASSWORD = "Tmp-4Kq7x"


def _load(name: str) -> list[dict[str, Any]]:
    data: list[dict[str, Any]] = json.loads((SEED_DIR / name).read_text(encoding="utf-8"))
    return data


def _today() -> dt.date:
    return today_in(get_settings().timezone)


def _find_or_create_courier(db: Session, row: dict[str, Any]) -> Courier:
    courier = db.scalars(
        select(Courier).where(Courier.phone == row["phone"], Courier.is_active)
    ).first()
    if courier is None:
        courier = Courier(full_name=row["fullName"], phone=row["phone"], type=row["type"])
        db.add(courier)
        db.flush()
    return courier


def seed_demo_couriers(db: Session) -> None:
    today = _today()
    for row in _load("demo_couriers.json"):
        courier = _find_or_create_courier(db, row)
        if row["availableToday"]:
            courier_repository.set_available(db, [courier.id], today, True)
        if db.scalars(select(User).where(User.courier_id == courier.id)).first() is None:
            temporary = row["phone"] == FIRST_LOGIN_PHONE
            password = FIRST_LOGIN_PASSWORD if temporary else DEMO_PASSWORD
            account_service.create_courier_account(db, courier, password, temporary=temporary)
    db.flush()


def _free_id(db: Session, wanted: str) -> str:
    if parcel_repository.get(db, wanted) is None:
        return wanted
    return str(parcel_repository.next_number(db))


def seed_demo_parcels(db: Session) -> None:
    today = _today()
    if parcel_repository.list_by_date(db, today):
        return
    for row in _load("demo_parcels.json"):
        parcel = Parcel(
            id=_free_id(db, row["id"]),
            delivery_date=today,
            address=row["address"],
            city=row["city"],
            lat=row["lat"],
            lng=row["lng"],
            weight_kg=row["weightKg"],
            length_cm=row["length"],
            width_cm=row["width"],
            height_cm=row["height"],
            priority=row["priority"],
            status="new",
        )
        db.add(parcel)
        db.flush()
        db.add(ParcelEvent(parcel_id=parcel.id, event="created", to_date=today))
    db.flush()
