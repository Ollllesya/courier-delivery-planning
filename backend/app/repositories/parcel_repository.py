import datetime as dt

from sqlalchemy import delete, select, text
from sqlalchemy.orm import Session

from app.db.models import Parcel, ParcelEvent, PlanUnassigned

FIRST_PARCEL_NUMBER = 20001
_NUMBER_LOCK_KEY = 6_020_001
_NEXT_NUMBER_SQL = text(
    "SELECT max(CASE WHEN id ~ '^[0-9]{1,15}$' THEN id::bigint END) FROM parcels"
)


def list_by_date(db: Session, date: dt.date) -> list[Parcel]:
    stmt = select(Parcel).where(Parcel.delivery_date == date).order_by(Parcel.created_at, Parcel.id)
    return list(db.scalars(stmt).all())


def get(db: Session, parcel_id: str) -> Parcel | None:
    return db.get(Parcel, parcel_id)


def get_many(db: Session, parcel_ids: list[str]) -> dict[str, Parcel]:
    stmt = select(Parcel).where(Parcel.id.in_(parcel_ids))
    return {p.id: p for p in db.scalars(stmt).all()}


def add(db: Session, parcel: Parcel) -> Parcel:
    db.add(parcel)
    db.flush()
    return parcel


def delete_parcel(db: Session, parcel: Parcel) -> None:
    db.delete(parcel)
    db.flush()


def next_number(db: Session) -> int:
    db.execute(text("SELECT pg_advisory_xact_lock(:key)"), {"key": _NUMBER_LOCK_KEY})
    highest = db.execute(_NEXT_NUMBER_SQL).scalar()
    return max((highest or 0) + 1, FIRST_PARCEL_NUMBER)


def remove_from_unassigned(db: Session, parcel_id: str) -> None:
    db.execute(delete(PlanUnassigned).where(PlanUnassigned.parcel_id == parcel_id))


def add_event(
    db: Session,
    parcel_id: str,
    event: str,
    *,
    from_date: dt.date | None = None,
    to_date: dt.date | None = None,
    reason: str | None = None,
    comment: str | None = None,
    user_id: int | None = None,
) -> None:
    db.add(
        ParcelEvent(
            parcel_id=parcel_id,
            event=event,
            from_date=from_date,
            to_date=to_date,
            reason=reason,
            comment=comment,
            user_id=user_id,
        )
    )
    db.flush()
