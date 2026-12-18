import logging
import sys
from typing import Any, cast

from sqlalchemy import CursorResult, Delete, delete, func, select
from sqlalchemy.orm import Session

from app.db.models import (
    Courier,
    Parcel,
    ParcelEvent,
    Plan,
    PlanUnassigned,
    Trip,
    TripStop,
    User,
)
from app.db.session import get_session_factory

logger = logging.getLogger(__name__)

PROMPT = "Очистити всі посилки, кур'єрів і плани? (y/N) "


def _run(db: Session, statement: Delete) -> int:
    result = db.execute(statement)
    return cast(CursorResult[Any], result).rowcount


def empty_database(db: Session) -> dict[str, int]:
    removed: dict[str, int] = {}
    for name, model in (
        ("trip_stops", TripStop),
        ("trips", Trip),
        ("plan_unassigned", PlanUnassigned),
        ("plans", Plan),
        ("parcel_events", ParcelEvent),
        ("parcels", Parcel),
    ):
        removed[name] = _run(db, delete(model))
    removed["users (courier)"] = _run(db, delete(User).where(User.role == "courier"))
    removed["couriers"] = _run(db, delete(Courier))
    return removed


def main() -> int:
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    if input(PROMPT).strip().lower() not in {"y", "yes", "т", "так"}:
        logger.info("Скасовано, нічого не змінено.")
        return 1
    with get_session_factory()() as db:
        removed = empty_database(db)
        db.commit()
        dispatchers = db.scalar(
            select(func.count()).select_from(User).where(User.role == "dispatcher")
        )
    for name, count in removed.items():
        logger.info("Видалено з %s: %s", name, count)
    logger.info("Диспетчерів у базі: %s", dispatchers)
    return 0


if __name__ == "__main__":
    sys.exit(main())
