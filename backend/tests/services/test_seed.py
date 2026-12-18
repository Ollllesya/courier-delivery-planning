from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.db.models import Courier, CourierAvailability, CourierType, Depot, Parcel, User
from app.domain.clock import today_in
from app.seed.seed import run_seed


def count(session: Session, model: type) -> int:
    return session.scalar(select(func.count()).select_from(model)) or 0


def test_seed_is_idempotent(session: Session) -> None:
    run_seed(session)
    run_seed(session)
    assert count(session, User) == 31
    assert count(session, Courier) == 30
    assert count(session, CourierType) == 3
    assert count(session, Depot) == 1
    assert count(session, Parcel) == 148


def test_seed_demo_composition(session: Session) -> None:
    run_seed(session)
    kinds = dict(session.execute(select(Courier.type, func.count()).group_by(Courier.type)).all())
    assert kinds == {"car": 12, "bike": 10, "walk": 8}
    today = today_in(get_settings().timezone)
    assert count_where(session, CourierAvailability, CourierAvailability.date == today) == 26
    parcels = list(session.scalars(select(Parcel).where(Parcel.delivery_date == today)))
    assert len(parcels) == 148
    assert sum(p.priority == "high" for p in parcels) == 12
    assert sum(p.lat is None for p in parcels) == 2
    assert any(p.address == "вул. Сагайдачн, 4а" and p.lat is None for p in parcels)
    assert sum(max(p.length_cm, p.width_cm, p.height_cm) >= 150 for p in parcels) == 1


def test_seed_accounts(session: Session) -> None:
    run_seed(session)
    first = session.scalars(select(User).where(User.phone == "+380503880247")).one()
    assert first.must_change_password is True
    assert first.temp_password_expires_at is not None
    maria = session.scalars(select(User).where(User.phone == "+380672145510")).one()
    assert maria.must_change_password is False
    assert maria.full_name == "Марія Коваленко"
    permanent = session.scalars(select(User).where(User.role == "courier")).all()
    assert sum(u.must_change_password for u in permanent) == 1


def count_where(session: Session, model: type, condition: object) -> int:
    stmt = select(func.count()).select_from(model).where(condition)
    return session.scalar(stmt) or 0
