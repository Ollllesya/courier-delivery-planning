import datetime as dt

from sqlalchemy import delete, select
from sqlalchemy.orm import Session, selectinload

from app.db.models import (
    Courier,
    CourierAvailability,
    CourierType,
    Depot,
    Parcel,
    ParcelEvent,
    Plan,
    Trip,
    TripStop,
)


def get_by_date(db: Session, date: dt.date) -> Plan | None:
    stmt = (
        select(Plan)
        .where(Plan.delivery_date == date)
        .options(selectinload(Plan.trips).selectinload(Trip.stops), selectinload(Plan.unassigned))
    )
    return db.scalars(stmt).first()


def get(db: Session, plan_id: int) -> Plan | None:
    stmt = (
        select(Plan)
        .where(Plan.id == plan_id)
        .options(selectinload(Plan.trips).selectinload(Trip.stops), selectinload(Plan.unassigned))
    )
    return db.scalars(stmt).first()


def get_depot(db: Session) -> Depot | None:
    return db.scalars(select(Depot).order_by(Depot.id.desc())).first()


def get_configured_depot(db: Session) -> Depot | None:
    depot = get_depot(db)
    if depot is None or not (depot.address or "").strip():
        return None
    return depot


def depot_of_plan(db: Session, plan: Plan) -> Depot | None:
    depot_id = next((trip.depot_id for trip in plan.trips), None)
    depot = db.get(Depot, depot_id) if depot_id is not None else None
    return depot or get_depot(db)


def list_type_rows(db: Session) -> list[CourierType]:
    return list(db.scalars(select(CourierType)).all())


def list_available_couriers(db: Session, date: dt.date) -> list[Courier]:
    stmt = (
        select(Courier)
        .join(CourierAvailability, CourierAvailability.courier_id == Courier.id)
        .where(Courier.is_active, CourierAvailability.date == date)
        .order_by(Courier.id)
    )
    return list(db.scalars(stmt).all())


def parcels_of_plan(db: Session, plan_id: int) -> list[Parcel]:
    stmt = (
        select(Parcel)
        .join(TripStop, TripStop.parcel_id == Parcel.id)
        .join(Trip, Trip.id == TripStop.trip_id)
        .where(Trip.plan_id == plan_id)
        .order_by(Parcel.id)
    )
    return list(db.scalars(stmt).all())


def delete_plan(db: Session, plan: Plan) -> None:
    db.delete(plan)
    db.flush()


def add_plan(db: Session, plan: Plan) -> Plan:
    db.add(plan)
    db.flush()
    return plan


def add_events(db: Session, parcel_ids: list[str], event: str, user_id: int | None) -> None:
    db.add_all(ParcelEvent(parcel_id=pid, event=event, user_id=user_id) for pid in parcel_ids)
    db.flush()


def detach_parcel(db: Session, parcel_id: str) -> None:
    stops = db.scalars(select(TripStop).where(TripStop.parcel_id == parcel_id)).all()
    for stop in stops:
        trip = db.get(Trip, stop.trip_id)
        db.delete(stop)
        db.flush()
        if trip is None:
            continue
        db.refresh(trip)
        if not trip.stops:
            db.execute(delete(Trip).where(Trip.id == trip.id))
        else:
            for order, left in enumerate(trip.stops, start=1):
                left.stop_order = order
    db.flush()


def trips_of_courier(db: Session, plan_id: int, courier_id: int) -> list[Trip]:
    stmt = (
        select(Trip)
        .where(Trip.plan_id == plan_id, Trip.courier_id == courier_id)
        .options(selectinload(Trip.stops))
        .order_by(Trip.number)
    )
    return list(db.scalars(stmt).all())


def courier_owns_parcel(db: Session, courier_id: int, parcel_id: str, date: dt.date) -> bool:
    stmt = (
        select(TripStop.id)
        .join(Trip, Trip.id == TripStop.trip_id)
        .join(Plan, Plan.id == Trip.plan_id)
        .where(
            TripStop.parcel_id == parcel_id,
            Trip.courier_id == courier_id,
            Plan.delivery_date == date,
        )
    )
    return db.scalars(stmt).first() is not None
