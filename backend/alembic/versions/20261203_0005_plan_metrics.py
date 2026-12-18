
import datetime as dt
import math
from collections import defaultdict
from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0005"
down_revision: str | None = "0004"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

EARTH_RADIUS_KM = 6371.0088
SHIFT_START_MINUTE = 9 * 60
PRIORITY_WEIGHT = {"medium": 1, "high": 3}
CONSTRAINT = "ck_plans_weights_valid"


def _haversine_km(a: tuple[float, float], b: tuple[float, float]) -> float:
    lat1, lat2 = math.radians(a[0]), math.radians(b[0])
    d_lat = lat2 - lat1
    d_lng = math.radians(b[1] - a[1])
    h = math.sin(d_lat / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(d_lng / 2) ** 2
    return 2 * EARTH_RADIUS_KM * math.asin(math.sqrt(h))


def _minute(value: dt.time) -> int:
    return value.hour * 60 + value.minute


def _backfill_metrics() -> None:
    bind = op.get_bind()
    depot = bind.execute(sa.text("SELECT lat, lng FROM depots ORDER BY id LIMIT 1")).first()
    types = {
        row.type: row
        for row in bind.execute(
            sa.text(
                "SELECT type, speed_kmh, detour_factor, load_minutes, service_minutes,"
                " cost_per_courier, cost_per_hour FROM courier_types"
            )
        )
    }
    trips = bind.execute(
        sa.text(
            "SELECT t.id, t.plan_id, t.courier_id, t.start_time, t.end_time, c.type"
            " FROM trips t JOIN couriers c ON c.id = t.courier_id ORDER BY t.plan_id, t.number"
        )
    ).all()
    stops: dict[int, list[tuple[float, float, str]]] = defaultdict(list)
    for row in bind.execute(
        sa.text(
            "SELECT s.trip_id, p.lat, p.lng, p.priority FROM trip_stops s"
            " JOIN parcels p ON p.id = s.parcel_id ORDER BY s.trip_id, s.stop_order"
        )
    ):
        stops[row.trip_id].append((row.lat, row.lng, row.priority))
    cost: dict[int, float] = defaultdict(float)
    weighted: dict[int, float] = defaultdict(float)
    weights: dict[int, int] = defaultdict(int)
    by_courier: dict[tuple[int, int], list] = defaultdict(list)
    for trip in trips:
        by_courier[(trip.plan_id, trip.courier_id)].append(trip)
    for (plan_id, _), items in by_courier.items():
        params = types[items[0].type]
        cost_per_courier, cost_per_hour = (
            float(params.cost_per_courier),
            float(params.cost_per_hour),
        )
        hours_minutes = _minute(items[-1].end_time) - _minute(items[0].start_time)
        cost[plan_id] += cost_per_courier + cost_per_hour * hours_minutes / 60
        minutes_per_km = params.detour_factor / params.speed_kmh * 60
        for trip in items:
            clock = _minute(trip.start_time) + params.load_minutes
            previous = (depot.lat, depot.lng) if depot else None
            for lat, lng, priority in stops[trip.id]:
                if previous is not None:
                    clock += _haversine_km(previous, (lat, lng)) * minutes_per_km
                weight = PRIORITY_WEIGHT[priority]
                weighted[plan_id] += weight * (clock - SHIFT_START_MINUTE)
                weights[plan_id] += weight
                clock += params.service_minutes
                previous = (lat, lng)
    for plan_id in cost:
        average = weighted[plan_id] / weights[plan_id] if weights[plan_id] else 0.0
        bind.execute(
            sa.text(
                "UPDATE plans SET total_cost = :c, avg_delivery_minutes = :t WHERE id = :id"
            ).bindparams(c=round(cost[plan_id], 2), t=round(average, 1), id=plan_id)
        )


def upgrade() -> None:
    op.add_column(
        "plans",
        sa.Column("cost_weight", sa.Numeric(3, 2), server_default="0.50", nullable=False),
    )
    op.add_column(
        "plans",
        sa.Column("time_weight", sa.Numeric(3, 2), server_default="0.50", nullable=False),
    )
    op.add_column(
        "plans", sa.Column("total_cost", sa.Numeric(12, 2), server_default="0", nullable=False)
    )
    op.add_column(
        "plans",
        sa.Column("avg_delivery_minutes", sa.Numeric(7, 1), server_default="0", nullable=False),
    )
    _backfill_metrics()
    op.create_check_constraint(
        op.f(CONSTRAINT),
        "plans",
        "cost_weight >= 0 AND cost_weight <= 1 AND time_weight >= 0 AND time_weight <= 1"
        " AND cost_weight + time_weight = 1",
    )
    op.create_check_constraint(
        op.f("ck_plans_metrics_non_negative"),
        "plans",
        "total_cost >= 0 AND avg_delivery_minutes >= 0",
    )


def downgrade() -> None:
    op.drop_constraint(op.f("ck_plans_metrics_non_negative"), "plans", type_="check")
    op.drop_constraint(op.f(CONSTRAINT), "plans", type_="check")
    for column in ("avg_delivery_minutes", "total_cost", "time_weight", "cost_weight"):
        op.drop_column("plans", column)
