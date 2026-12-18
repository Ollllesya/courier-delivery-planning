import datetime as dt

import pytest
from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db.models import Courier, CourierType, Parcel, ParcelEvent, Plan, PlanUnassigned, User

TODAY = dt.date(2026, 10, 7)


def _parcel(**overrides: object) -> Parcel:
    values: dict[str, object] = {
        "id": "20481",
        "delivery_date": TODAY,
        "address": "вул. Хрещатик, 22",
        "city": "Київ",
        "lat": 50.447,
        "lng": 30.522,
        "weight_kg": 1.2,
        "length_cm": 30,
        "width_cm": 20,
        "height_cm": 10,
    }
    values.update(overrides)
    return Parcel(**values)


def _car_type() -> CourierType:
    return CourierType(
        type="car",
        speed_kmh=25,
        max_parcel_weight_kg=50,
        max_parcel_length_cm=120,
        max_parcel_width_cm=80,
        max_parcel_height_cm=60,
        trip_max_weight_kg=100,
        trip_max_volume_l=400,
        max_leg_minutes=40,
        load_minutes=15,
        service_minutes=6,
        detour_factor=1.4,
        cost_per_courier=400,
        cost_per_hour=200,
    )


def test_parcel_defaults(session: Session) -> None:
    session.add(_parcel())
    session.flush()
    parcel = session.scalars(select(Parcel)).one()
    assert (parcel.status, parcel.priority) == ("new", "medium")
    assert parcel.created_at is not None


@pytest.mark.parametrize(
    "overrides",
    [
        {"weight_kg": 0},
        {"length_cm": -1},
        {"status": "lost"},
        {"priority": "low"},
        {"lat": None},
    ],
)
def test_parcel_rejects_invalid(session: Session, overrides: dict[str, object]) -> None:
    session.add(_parcel(**overrides))
    with pytest.raises(IntegrityError):
        session.flush()


def test_courier_type_params_must_be_positive(session: Session) -> None:
    car = _car_type()
    car.speed_kmh = 0
    session.add(car)
    with pytest.raises(IntegrityError):
        session.flush()


def test_active_courier_phone_is_unique(session: Session) -> None:
    session.add(_car_type())
    session.flush()
    session.add(Courier(full_name="Марія", phone="+380672145510", type="car"))
    session.flush()
    session.add(Courier(full_name="Дубль", phone="+380672145510", type="car"))
    with pytest.raises(IntegrityError):
        session.flush()


def test_phone_is_reusable_after_soft_delete(session: Session) -> None:
    session.add(_car_type())
    session.flush()
    session.add(Courier(full_name="Марія", phone="+380672145510", type="car", is_active=False))
    session.flush()
    session.add(Courier(full_name="Нова", phone="+380672145510", type="car"))
    session.flush()


def test_user_role_fields_are_enforced(session: Session) -> None:
    session.add(User(password_hash="x", role="dispatcher", full_name="Без логіна"))
    with pytest.raises(IntegrityError):
        session.flush()


def test_one_plan_per_date(session: Session) -> None:
    session.add(Plan(delivery_date=TODAY, algorithm="alns-v1"))
    session.flush()
    session.add(Plan(delivery_date=TODAY, algorithm="alns-v1"))
    with pytest.raises(IntegrityError):
        session.flush()


@pytest.mark.parametrize("factor", [0, 0.99, 3.01, -1])
def test_detour_factor_must_be_between_1_and_3(session: Session, factor: float) -> None:
    car = _car_type()
    car.detour_factor = factor
    session.add(car)
    with pytest.raises(IntegrityError):
        session.flush()


@pytest.mark.parametrize("factor", [1.0, 1.4, 3.0])
def test_detour_factor_bounds_are_inclusive(session: Session, factor: float) -> None:
    car = _car_type()
    car.detour_factor = factor
    session.add(car)
    session.flush()


def test_plan_total_trip_minutes_defaults_to_zero(session: Session) -> None:
    plan = Plan(delivery_date=TODAY, algorithm="alns-v1")
    session.add(plan)
    session.flush()
    session.refresh(plan)
    assert plan.total_trip_minutes == 0


def test_unassigned_reason_unreachable_is_allowed_and_unknown_is_not(session: Session) -> None:
    plan = Plan(delivery_date=TODAY, algorithm="alns-v1")
    session.add_all([plan, _parcel()])
    session.flush()
    session.add(PlanUnassigned(plan_id=plan.id, parcel_id="20481", reason="unreachable"))
    session.flush()
    session.add(_parcel(id="20482"))
    session.flush()
    session.add(PlanUnassigned(plan_id=plan.id, parcel_id="20482", reason="whatever"))
    with pytest.raises(IntegrityError):
        session.flush()


def test_parcel_events_are_validated_and_deleted_with_parcel(session: Session) -> None:
    session.add(_parcel())
    session.flush()
    session.add(ParcelEvent(parcel_id="20481", event="rescheduled", from_date=TODAY, to_date=TODAY))
    session.flush()
    session.execute(delete(Parcel).where(Parcel.id == "20481"))
    assert session.scalars(select(ParcelEvent)).all() == []

    session.add(_parcel(id="20490"))
    session.flush()
    session.add(ParcelEvent(parcel_id="20490", event="exploded"))
    with pytest.raises(IntegrityError):
        session.flush()


@pytest.mark.parametrize("field", ["cost_per_courier", "cost_per_hour"])
def test_courier_costs_must_not_be_negative(session: Session, field: str) -> None:
    car = _car_type()
    setattr(car, field, -0.01)
    session.add(car)
    with pytest.raises(IntegrityError):
        session.flush()


def test_courier_costs_may_be_zero(session: Session) -> None:
    car = _car_type()
    car.cost_per_courier = 0
    car.cost_per_hour = 0
    session.add(car)
    session.flush()
