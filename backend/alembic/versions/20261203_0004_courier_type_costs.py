
from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0004"
down_revision: str | None = "0003"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

DEFAULT_COSTS = {"walk": (200, 120), "bike": (250, 140), "car": (400, 200)}


def upgrade() -> None:
    op.add_column("courier_types", sa.Column("cost_per_courier", sa.Numeric(10, 2), nullable=True))
    op.add_column("courier_types", sa.Column("cost_per_hour", sa.Numeric(10, 2), nullable=True))
    for kind, (per_courier, per_hour) in DEFAULT_COSTS.items():
        op.execute(
            sa.text(
                "UPDATE courier_types SET cost_per_courier = :c, cost_per_hour = :h WHERE type = :t"
            ).bindparams(c=per_courier, h=per_hour, t=kind)
        )
    op.alter_column("courier_types", "cost_per_courier", nullable=False)
    op.alter_column("courier_types", "cost_per_hour", nullable=False)
    op.create_check_constraint(
        op.f("ck_courier_types_costs_non_negative"),
        "courier_types",
        "cost_per_courier >= 0 AND cost_per_hour >= 0",
    )


def downgrade() -> None:
    op.drop_constraint(op.f("ck_courier_types_costs_non_negative"), "courier_types", type_="check")
    op.drop_column("courier_types", "cost_per_hour")
    op.drop_column("courier_types", "cost_per_courier")
