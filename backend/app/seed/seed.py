import logging

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import CourierType, Depot
from app.db.session import get_session_factory
from app.repositories import user_repository
from app.seed.demo import seed_demo_couriers, seed_demo_parcels
from app.services import account_service

logger = logging.getLogger(__name__)

DEPOT_LAT = 50.4501
DEPOT_LNG = 30.5234
DEPOT_ADDRESS = "майдан Незалежності, Київ"

TYPE_PARAMS: dict[str, dict[str, float]] = {
    "walk": {
        "speed_kmh": 5, "max_parcel_weight_kg": 5, "max_parcel_length_cm": 40,
        "max_parcel_width_cm": 30, "max_parcel_height_cm": 30, "trip_max_weight_kg": 10,
        "trip_max_volume_l": 40, "max_leg_minutes": 25, "load_minutes": 5, "service_minutes": 3,
        "detour_factor": 1.20, "cost_per_courier": 200, "cost_per_hour": 120,
    },
    "bike": {
        "speed_kmh": 15, "max_parcel_weight_kg": 10, "max_parcel_length_cm": 60,
        "max_parcel_width_cm": 40, "max_parcel_height_cm": 40, "trip_max_weight_kg": 20,
        "trip_max_volume_l": 80, "max_leg_minutes": 25, "load_minutes": 8, "service_minutes": 3,
        "detour_factor": 1.25, "cost_per_courier": 250, "cost_per_hour": 140,
    },
    "car": {
        "speed_kmh": 25, "max_parcel_weight_kg": 50, "max_parcel_length_cm": 120,
        "max_parcel_width_cm": 80, "max_parcel_height_cm": 60, "trip_max_weight_kg": 100,
        "trip_max_volume_l": 400, "max_leg_minutes": 40, "load_minutes": 15, "service_minutes": 6,
        "detour_factor": 1.40, "cost_per_courier": 400, "cost_per_hour": 200,
    },
}

DEMO_DISPATCHER = ("dispatcher", "Диспетчер", "dispatcher123")


def seed_courier_types(db: Session) -> None:
    existing = set(db.scalars(select(CourierType.type)))
    for kind, params in TYPE_PARAMS.items():
        if kind not in existing:
            db.add(CourierType(type=kind, **params))
    db.flush()


def seed_depot(db: Session) -> None:
    if db.scalars(select(Depot)).first() is None:
        db.add(
            Depot(name="Сортувальний центр", address=DEPOT_ADDRESS, lat=DEPOT_LAT, lng=DEPOT_LNG)
        )
        db.flush()


def seed_users(db: Session) -> None:
    login, full_name, password = DEMO_DISPATCHER
    if user_repository.get_user_by_login(db, login) is None:
        account_service.create_dispatcher(db, login, full_name, password)


def run_seed(db: Session) -> None:
    seed_courier_types(db)
    seed_depot(db)
    seed_users(db)
    seed_demo_couriers(db)
    seed_demo_parcels(db)
    db.commit()


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    with get_session_factory()() as db:
        run_seed(db)
    logger.info("Демо-дані готові (повторний запуск нічого не дублює).")


if __name__ == "__main__":
    main()
