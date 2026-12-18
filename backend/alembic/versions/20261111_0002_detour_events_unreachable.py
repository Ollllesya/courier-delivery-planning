
from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0002"
down_revision: str | None = "0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

DEFAULT_DETOUR = {"walk": 1.20, "bike": 1.25, "car": 1.40}
OLD_REASONS = "'addressNotRecognized', 'tooBigForAnyType', 'notEnoughCouriers'"
NEW_REASONS = "'addressNotRecognized', 'tooBigForAnyType', 'unreachable', 'notEnoughCouriers'"
EVENTS = "'created', 'assigned', 'delivered', 'failed', 'reset', 'rescheduled'"


def upgrade() -> None:
    op.add_column("courier_types", sa.Column("detour_factor", sa.Float(), nullable=True))
    for kind, factor in DEFAULT_DETOUR.items():
        op.execute(
            sa.text("UPDATE courier_types SET detour_factor = :f WHERE type = :t").bindparams(
                f=factor, t=kind
            )
        )
    op.execute("UPDATE courier_types SET detour_factor = 1.4 WHERE detour_factor IS NULL")
    op.alter_column("courier_types", "detour_factor", nullable=False)
    op.create_check_constraint(
        op.f("ck_courier_types_detour_range"),
        "courier_types",
        "detour_factor >= 1.0 AND detour_factor <= 3.0",
    )

    op.add_column(
        "plans",
        sa.Column("total_trip_minutes", sa.Integer(), server_default="0", nullable=False),
    )

    op.drop_constraint(op.f("ck_plan_unassigned_reason_valid"), "plan_unassigned", type_="check")
    op.create_check_constraint(
        op.f("ck_plan_unassigned_reason_valid"), "plan_unassigned", f"reason IN ({NEW_REASONS})"
    )

    op.create_table(
        "parcel_events",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("parcel_id", sa.String(length=32), nullable=False),
        sa.Column("event", sa.String(length=12), nullable=False),
        sa.Column("from_date", sa.Date(), nullable=True),
        sa.Column("to_date", sa.Date(), nullable=True),
        sa.Column("reason", sa.String(length=30), nullable=True),
        sa.Column("comment", sa.String(length=200), nullable=True),
        sa.Column("user_id", sa.Integer(), nullable=True),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.CheckConstraint(f"event IN ({EVENTS})", name=op.f("ck_parcel_events_event_valid")),
        sa.ForeignKeyConstraint(
            ["parcel_id"],
            ["parcels.id"],
            name=op.f("fk_parcel_events_parcel_id_parcels"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name=op.f("fk_parcel_events_user_id_users"),
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_parcel_events")),
    )
    op.create_index("ix_parcel_events_parcel_id", "parcel_events", ["parcel_id"])


def downgrade() -> None:
    op.drop_index("ix_parcel_events_parcel_id", table_name="parcel_events")
    op.drop_table("parcel_events")

    op.execute("DELETE FROM plan_unassigned WHERE reason = 'unreachable'")
    op.drop_constraint(op.f("ck_plan_unassigned_reason_valid"), "plan_unassigned", type_="check")
    op.create_check_constraint(
        op.f("ck_plan_unassigned_reason_valid"), "plan_unassigned", f"reason IN ({OLD_REASONS})"
    )

    op.drop_column("plans", "total_trip_minutes")

    op.drop_constraint(op.f("ck_courier_types_detour_range"), "courier_types", type_="check")
    op.drop_column("courier_types", "detour_factor")
