from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.cli.empty_database import empty_database
from app.db.models import (
    Courier,
    CourierType,
    Depot,
    GeocodeCache,
    Parcel,
    ParcelEvent,
    Plan,
    Trip,
    TripStop,
    User,
)
from app.seed.seed import run_seed


def count(session: Session, model: type) -> int:
    return session.scalar(select(func.count()).select_from(model)) or 0


def test_empty_database_keeps_dispatcher_types_depot_and_cache(session: Session) -> None:
    run_seed(session)
    session.add(GeocodeCache(address_key="тест", lat=50.45, lng=30.52))
    session.flush()

    empty_database(session)

    for model in (Parcel, ParcelEvent, Plan, Trip, TripStop, Courier):
        assert count(session, model) == 0
    assert count(session, User) == 1
    assert session.scalar(select(User.login)) == "dispatcher"
    assert count(session, CourierType) == 3
    assert count(session, Depot) == 1
    assert count(session, GeocodeCache) == 1
    empty_database(session)
