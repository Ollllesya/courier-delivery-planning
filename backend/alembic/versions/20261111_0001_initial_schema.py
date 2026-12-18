
from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0001"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "courier_types",
        sa.Column("type", sa.String(length=10), nullable=False),
        sa.Column("speed_kmh", sa.Float(), nullable=False),
        sa.Column("max_parcel_weight_kg", sa.Float(), nullable=False),
        sa.Column("max_parcel_length_cm", sa.Float(), nullable=False),
        sa.Column("max_parcel_width_cm", sa.Float(), nullable=False),
        sa.Column("max_parcel_height_cm", sa.Float(), nullable=False),
        sa.Column("trip_max_weight_kg", sa.Float(), nullable=False),
        sa.Column("trip_max_volume_l", sa.Float(), nullable=False),
        sa.Column("max_leg_minutes", sa.Integer(), nullable=False),
        sa.Column("load_minutes", sa.Integer(), nullable=False),
        sa.Column("service_minutes", sa.Integer(), nullable=False),
        sa.CheckConstraint(
            "type IN ('walk', 'bike', 'car')", name=op.f("ck_courier_types_type_valid")
        ),
        sa.CheckConstraint(
            "speed_kmh > 0 AND max_parcel_weight_kg > 0 AND max_parcel_length_cm > 0 AND max_parcel_width_cm > 0 AND max_parcel_height_cm > 0 AND trip_max_weight_kg > 0 AND trip_max_volume_l > 0 AND max_leg_minutes > 0 AND load_minutes > 0 AND service_minutes > 0",
            name=op.f("ck_courier_types_params_positive"),
        ),
        sa.PrimaryKeyConstraint("type", name=op.f("pk_courier_types")),
    )
    op.create_table(
        "depots",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("lat", sa.Float(), nullable=False),
        sa.Column("lng", sa.Float(), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_depots")),
    )
    op.create_table(
        "parcels",
        sa.Column("id", sa.String(length=32), nullable=False),
        sa.Column("delivery_date", sa.Date(), nullable=False),
        sa.Column("address", sa.String(length=200), nullable=False),
        sa.Column("city", sa.String(length=80), nullable=False),
        sa.Column("lat", sa.Float(), nullable=True),
        sa.Column("lng", sa.Float(), nullable=True),
        sa.Column("weight_kg", sa.Float(), nullable=False),
        sa.Column("length_cm", sa.Float(), nullable=False),
        sa.Column("width_cm", sa.Float(), nullable=False),
        sa.Column("height_cm", sa.Float(), nullable=False),
        sa.Column("priority", sa.String(length=10), server_default="medium", nullable=False),
        sa.Column("status", sa.String(length=10), server_default="new", nullable=False),
        sa.Column("failure_reason", sa.String(length=30), nullable=True),
        sa.Column("failure_comment", sa.String(length=200), nullable=True),
        sa.Column("status_changed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "priority IN ('medium', 'high')", name=op.f("ck_parcels_priority_valid")
        ),
        sa.CheckConstraint(
            "status IN ('new', 'assigned', 'delivered', 'failed')",
            name=op.f("ck_parcels_status_valid"),
        ),
        sa.CheckConstraint(
            "(lat IS NULL) = (lng IS NULL)", name=op.f("ck_parcels_coordinates_pair")
        ),
        sa.CheckConstraint(
            "weight_kg > 0 AND length_cm > 0 AND width_cm > 0 AND height_cm > 0",
            name=op.f("ck_parcels_size_positive"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_parcels")),
    )
    op.create_index("ix_parcels_delivery_date", "parcels", ["delivery_date"], unique=False)
    op.create_index("ix_parcels_status", "parcels", ["status"], unique=False)
    op.create_table(
        "plans",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("delivery_date", sa.Date(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("algorithm", sa.String(length=30), nullable=False),
        sa.Column("couriers_used_walk", sa.Integer(), nullable=False),
        sa.Column("couriers_used_bike", sa.Integer(), nullable=False),
        sa.Column("couriers_used_car", sa.Integer(), nullable=False),
        sa.Column("available_count", sa.Integer(), nullable=False),
        sa.Column("shortage_walk", sa.Integer(), nullable=True),
        sa.Column("shortage_bike", sa.Integer(), nullable=True),
        sa.Column("shortage_car", sa.Integer(), nullable=True),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_plans")),
        sa.UniqueConstraint("delivery_date", name=op.f("uq_plans_delivery_date")),
    )
    op.create_table(
        "couriers",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("full_name", sa.String(length=120), nullable=False),
        sa.Column("phone", sa.String(length=13), nullable=False),
        sa.Column("type", sa.String(length=10), nullable=False),
        sa.Column("available_today", sa.Boolean(), server_default="false", nullable=False),
        sa.Column("availability_date", sa.Date(), nullable=True),
        sa.Column("is_active", sa.Boolean(), server_default="true", nullable=False),
        sa.ForeignKeyConstraint(
            ["type"], ["courier_types.type"], name=op.f("fk_couriers_type_courier_types")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_couriers")),
    )
    op.create_index(
        "uq_couriers_phone_active",
        "couriers",
        ["phone"],
        unique=True,
        postgresql_where=sa.text("is_active"),
    )
    op.create_table(
        "plan_unassigned",
        sa.Column("plan_id", sa.Integer(), nullable=False),
        sa.Column("parcel_id", sa.String(length=32), nullable=False),
        sa.Column("reason", sa.String(length=30), nullable=False),
        sa.CheckConstraint(
            "reason IN ('addressNotRecognized', 'tooBigForAnyType', 'notEnoughCouriers')",
            name=op.f("ck_plan_unassigned_reason_valid"),
        ),
        sa.ForeignKeyConstraint(
            ["parcel_id"],
            ["parcels.id"],
            name=op.f("fk_plan_unassigned_parcel_id_parcels"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["plan_id"],
            ["plans.id"],
            name=op.f("fk_plan_unassigned_plan_id_plans"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("plan_id", "parcel_id", name=op.f("pk_plan_unassigned")),
    )
    op.create_table(
        "trips",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("plan_id", sa.Integer(), nullable=False),
        sa.Column("courier_id", sa.Integer(), nullable=False),
        sa.Column("number", sa.Integer(), nullable=False),
        sa.Column("start_time", sa.Time(), nullable=False),
        sa.Column("end_time", sa.Time(), nullable=False),
        sa.ForeignKeyConstraint(
            ["courier_id"], ["couriers.id"], name=op.f("fk_trips_courier_id_couriers")
        ),
        sa.ForeignKeyConstraint(
            ["plan_id"], ["plans.id"], name=op.f("fk_trips_plan_id_plans"), ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_trips")),
    )
    op.create_index("ix_trips_courier_id", "trips", ["courier_id"], unique=False)
    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("login", sa.String(length=64), nullable=True),
        sa.Column("phone", sa.String(length=13), nullable=True),
        sa.Column("password_hash", sa.String(length=100), nullable=False),
        sa.Column("role", sa.String(length=12), nullable=False),
        sa.Column("full_name", sa.String(length=120), nullable=False),
        sa.Column("courier_id", sa.Integer(), nullable=True),
        sa.Column("is_active", sa.Boolean(), server_default="true", nullable=False),
        sa.Column("token_version", sa.Integer(), server_default="0", nullable=False),
        sa.Column("must_change_password", sa.Boolean(), server_default="false", nullable=False),
        sa.Column("temp_password_expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_login_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "(role = 'dispatcher' AND login IS NOT NULL AND courier_id IS NULL) OR (role = 'courier' AND phone IS NOT NULL AND courier_id IS NOT NULL)",
            name=op.f("ck_users_role_fields"),
        ),
        sa.CheckConstraint("role IN ('dispatcher', 'courier')", name=op.f("ck_users_role_valid")),
        sa.ForeignKeyConstraint(
            ["courier_id"], ["couriers.id"], name=op.f("fk_users_courier_id_couriers")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_users")),
    )
    op.create_index("uq_users_login", "users", ["login"], unique=True)
    op.create_index(
        "uq_users_phone_active",
        "users",
        ["phone"],
        unique=True,
        postgresql_where=sa.text("is_active"),
    )
    op.create_table(
        "trip_stops",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("trip_id", sa.Integer(), nullable=False),
        sa.Column("parcel_id", sa.String(length=32), nullable=False),
        sa.Column("stop_order", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(
            ["parcel_id"], ["parcels.id"], name=op.f("fk_trip_stops_parcel_id_parcels")
        ),
        sa.ForeignKeyConstraint(
            ["trip_id"], ["trips.id"], name=op.f("fk_trip_stops_trip_id_trips"), ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_trip_stops")),
    )
    op.create_index(
        "ix_trip_stops_trip_id_stop_order", "trip_stops", ["trip_id", "stop_order"], unique=False
    )


def downgrade() -> None:
    op.drop_index("ix_trip_stops_trip_id_stop_order", table_name="trip_stops")
    op.drop_table("trip_stops")
    op.drop_index(
        "uq_users_phone_active", table_name="users", postgresql_where=sa.text("is_active")
    )
    op.drop_index("uq_users_login", table_name="users")
    op.drop_table("users")
    op.drop_index("ix_trips_courier_id", table_name="trips")
    op.drop_table("trips")
    op.drop_table("plan_unassigned")
    op.drop_index(
        "uq_couriers_phone_active", table_name="couriers", postgresql_where=sa.text("is_active")
    )
    op.drop_table("couriers")
    op.drop_table("plans")
    op.drop_index("ix_parcels_status", table_name="parcels")
    op.drop_index("ix_parcels_delivery_date", table_name="parcels")
    op.drop_table("parcels")
    op.drop_table("depots")
    op.drop_table("courier_types")
