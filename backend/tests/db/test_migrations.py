from collections.abc import Iterator

import pytest
from alembic.config import Config
from sqlalchemy import Engine, inspect, text

from alembic import command
from app.config import get_settings
from app.domain.models import Coordinate, CourierKind, Priority
from app.planning.evaluation import evaluate_plan
from app.planning.interface import (
    PlannedRoute,
    PlannedStop,
    PlannedTrip,
    PlanningCourier,
    PlanningParcel,
    PlanningRequest,
    TypeParams,
    haversine_provider,
)
from app.seed.seed import DEPOT_LAT, DEPOT_LNG, TYPE_PARAMS


def _config() -> Config:
    config = Config("alembic.ini")
    config.set_main_option("sqlalchemy.url", get_settings().test_database_url.replace("%", "%%"))
    return config


@pytest.fixture
def migrator(engine: Engine) -> Iterator[Config]:
    config = _config()
    command.downgrade(config, "base")
    yield config
    command.downgrade(config, "base")
    command.upgrade(config, "head")


def _columns(engine: Engine, table: str) -> set[str]:
    return {column["name"] for column in inspect(engine).get_columns(table)}


STOPS = [("A", 0.5, 0.3, "medium"), ("B", 1.0, -0.4, "high")]


def _insert_old_plan(engine: Engine) -> list[tuple[str, float, float, str]]:
    walk = TYPE_PARAMS["walk"]
    plain = {k: v for k, v in walk.items() if not k.startswith("cost_")}
    names = ", ".join(["type", "cost_per_courier", "cost_per_hour", *plain])
    values = ", ".join(["'walk'", "200", "120", *map(str, plain.values())])
    stops = STOPS
    with engine.begin() as connection:
        connection.execute(
            text(f"INSERT INTO courier_types ({names}) VALUES ({values})")
        )
        connection.execute(
            text("INSERT INTO depots (name, lat, lng) VALUES ('Склад', :lat, :lng)"),
            {"lat": DEPOT_LAT, "lng": DEPOT_LNG},
        )
        connection.execute(
            text(
                "INSERT INTO couriers (id, full_name, phone, type) "
                "VALUES (1, 'Тест', '+380501112233', 'walk')"
            )
        )
        for pid, north, east, priority in stops:
            connection.execute(
                text(
                    "INSERT INTO parcels (id, delivery_date, address, city, lat, lng, weight_kg,"
                    " length_cm, width_cm, height_cm, priority) VALUES (:id, '2026-10-07', 'a',"
                    " 'Київ', :lat, :lng, 1, 10, 10, 10, :priority)"
                ),
                {
                    "id": pid,
                    "lat": DEPOT_LAT + north / 100,
                    "lng": DEPOT_LNG + east / 100,
                    "priority": priority,
                },
            )
        connection.execute(
            text(
                "INSERT INTO plans (id, delivery_date, algorithm, total_trip_minutes,"
                " couriers_used_walk, couriers_used_bike, couriers_used_car, available_count)"
                " VALUES (1, '2026-10-07', 'alns-v1', 60, 1, 0, 0, 1)"
            )
        )
        connection.execute(
            text(
                "INSERT INTO trips (id, plan_id, courier_id, number, start_time, end_time)"
                " VALUES (1, 1, 1, 1, '09:00', '10:30')"
            )
        )
        for order, (pid, *_rest) in enumerate(stops, start=1):
            connection.execute(
                text("INSERT INTO trip_stops (trip_id, parcel_id, stop_order) VALUES (1, :p, :o)"),
                {"p": pid, "o": order},
            )
    return stops


def test_courier_costs_are_filled_for_existing_types_and_removed_on_downgrade(
    engine: Engine, migrator: Config
) -> None:
    command.upgrade(migrator, "0003")
    with engine.begin() as connection:
        for kind in ("walk", "bike", "car"):
            columns = {k: v for k, v in TYPE_PARAMS[kind].items() if not k.startswith("cost_")}
            names = ", ".join(["type", *columns])
            values = ", ".join([f"'{kind}'", *map(str, columns.values())])
            connection.execute(
                text(f"INSERT INTO courier_types ({names}) VALUES ({values})")
            )
    command.upgrade(migrator, "0004")
    with engine.connect() as connection:
        rows = connection.execute(
            text("SELECT type, cost_per_courier, cost_per_hour FROM courier_types ORDER BY type")
        ).all()
    assert [(r.type, float(r.cost_per_courier), float(r.cost_per_hour)) for r in rows] == [
        ("bike", 250, 140),
        ("car", 400, 200),
        ("walk", 200, 120),
    ]
    command.downgrade(migrator, "0003")
    assert "cost_per_courier" not in _columns(engine, "courier_types")


def test_old_plans_get_weights_and_metrics_equal_to_evaluate_plan(
    engine: Engine, migrator: Config
) -> None:
    command.upgrade(migrator, "0004")
    stops = _insert_old_plan(engine)
    command.upgrade(migrator, "0005")
    with engine.connect() as connection:
        plan = connection.execute(
            text("SELECT cost_weight, time_weight, total_cost, avg_delivery_minutes FROM plans")
        ).one()
    params = {
        CourierKind.WALK: TypeParams(
            CourierKind.WALK, 5, 5, 40, 30, 30, 10, 40, 25, 5, 3, 1.20, 200, 120
        )
    }
    parcels = [
        PlanningParcel(
            pid,
            Coordinate(DEPOT_LAT + north / 100, DEPOT_LNG + east / 100),
            1,
            10,
            10,
            10,
            Priority(priority),
        )
        for pid, north, east, priority in stops
    ]
    request = PlanningRequest(
        parcels=parcels,
        couriers=[PlanningCourier(1, CourierKind.WALK)],
        type_params=params,
        depot=Coordinate(DEPOT_LAT, DEPOT_LNG),
        travel_time=haversine_provider(params),
    )
    route = PlannedRoute(1, (PlannedTrip(1, 540, 630, (PlannedStop(1, "A"), PlannedStop(2, "B"))),))
    expected = evaluate_plan(request, [route])
    assert (float(plan.cost_weight), float(plan.time_weight)) == (0.5, 0.5)
    assert float(plan.total_cost) == pytest.approx(round(expected.total_cost, 2))
    assert float(plan.avg_delivery_minutes) == pytest.approx(
        round(expected.avg_delivery_minutes, 1)
    )
    assert float(plan.total_cost) == pytest.approx(200 + 120 * 90 / 60)
    command.downgrade(migrator, "0004")
    assert "total_cost" not in _columns(engine, "plans")


def test_trips_get_the_existing_depot_and_depot_is_removed_on_downgrade(
    engine: Engine, migrator: Config
) -> None:
    command.upgrade(migrator, "0004")
    _insert_old_plan(engine)
    command.upgrade(migrator, "0006")
    with engine.connect() as connection:
        depot_id = connection.execute(text("SELECT id FROM depots")).scalar_one()
        trips = connection.execute(text("SELECT depot_id FROM trips")).all()
        nullable = {c["name"]: c["nullable"] for c in inspect(connection).get_columns("trips")}
    assert [t.depot_id for t in trips] == [depot_id]
    assert nullable["depot_id"] is False
    command.downgrade(migrator, "0005")
    assert "depot_id" not in _columns(engine, "trips")


def test_geocode_cache_rows_get_migration_time_and_column_is_removed_on_downgrade(
    engine: Engine, migrator: Config
) -> None:
    command.upgrade(migrator, "0006")
    with engine.begin() as connection:
        connection.execute(
            text(
                "INSERT INTO geocode_cache (address_key, lat, lng)"
                " VALUES ('a', 1, 2), ('b', NULL, NULL)"
            )
        )
    command.upgrade(migrator, "0007")
    with engine.connect() as connection:
        ages = (
            connection.execute(text("SELECT now() - cached_at AS age FROM geocode_cache"))
            .scalars()
            .all()
        )
        nullable = {
            c["name"]: c["nullable"] for c in inspect(connection).get_columns("geocode_cache")
        }
    assert len(ages) == 2
    assert all(age.total_seconds() < 60 for age in ages)
    assert nullable["cached_at"] is False
    command.downgrade(migrator, "0006")
    assert "cached_at" not in _columns(engine, "geocode_cache")


def test_depot_address_is_optional_for_existing_rows_and_removed_on_downgrade(
    engine: Engine, migrator: Config
) -> None:
    command.upgrade(migrator, "0007")
    with engine.begin() as connection:
        connection.execute(
            text("INSERT INTO depots (name, lat, lng) VALUES ('Склад', 50.4501, 30.5234)")
        )
    command.upgrade(migrator, "0008")
    with engine.connect() as connection:
        address = connection.execute(text("SELECT address FROM depots")).scalar_one()
        nullable = {c["name"]: c["nullable"] for c in inspect(connection).get_columns("depots")}
    assert address is None
    assert nullable["address"] is True
    command.downgrade(migrator, "0007")
    assert "address" not in _columns(engine, "depots")


def test_courier_availability_moves_marks_into_a_table_and_back(
    engine: Engine, migrator: Config
) -> None:
    command.upgrade(migrator, "0008")
    with engine.begin() as connection:
        connection.execute(
            text(
                "INSERT INTO couriers"
                " (id, full_name, phone, type, available_today, availability_date)"
                " VALUES (1, 'А', '+380501110001', 'walk', true, '2020-01-01'),"
                "        (2, 'Б', '+380501110002', 'walk', false, '2020-01-01'),"
                "        (3, 'В', '+380501110003', 'walk', true, NULL),"
                "        (4, 'Г', '+380501110004', 'walk', false, NULL)"
            )
        )
    command.upgrade(migrator, "0009")
    with engine.connect() as connection:
        rows = connection.execute(
            text("SELECT courier_id, date FROM courier_availability ORDER BY courier_id")
        ).all()
    assert [(r[0], str(r[1])) for r in rows] == [(1, "2020-01-01")]
    columns = _columns(engine, "couriers")
    assert "available_today" not in columns and "availability_date" not in columns
    with engine.begin() as connection:
        connection.execute(
            text(
                "INSERT INTO courier_availability VALUES"
                " (1, '2020-02-02'), (1, '2999-02-02'), (1, '2999-01-01'), (2, '2020-03-03')"
            )
        )
    command.downgrade(migrator, "0008")
    with engine.connect() as connection:
        marks = connection.execute(
            text("SELECT id, available_today, availability_date FROM couriers ORDER BY id")
        ).all()
    assert (marks[0][1], str(marks[0][2])) == (True, "2999-01-01")
    assert (marks[1][1], str(marks[1][2])) == (True, "2020-03-03")
    assert [(m[1], m[2]) for m in marks[2:]] == [(False, None), (False, None)]
    assert "courier_availability" not in inspect(engine).get_table_names()
