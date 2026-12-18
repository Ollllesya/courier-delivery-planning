
from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0009"
down_revision: str | None = "0008"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "courier_availability",
        sa.Column("courier_id", sa.Integer(), nullable=False),
        sa.Column("date", sa.Date(), nullable=False),
        sa.ForeignKeyConstraint(
            ["courier_id"],
            ["couriers.id"],
            name=op.f("fk_courier_availability_courier_id_couriers"),
        ),
        sa.PrimaryKeyConstraint("courier_id", "date", name=op.f("pk_courier_availability")),
    )
    op.execute(
        "INSERT INTO courier_availability (courier_id, date) "
        "SELECT id, availability_date FROM couriers "
        "WHERE available_today AND availability_date IS NOT NULL"
    )
    op.drop_column("couriers", "available_today")
    op.drop_column("couriers", "availability_date")


def downgrade() -> None:
    op.add_column(
        "couriers",
        sa.Column("available_today", sa.Boolean(), server_default="false", nullable=False),
    )
    op.add_column("couriers", sa.Column("availability_date", sa.Date(), nullable=True))
    op.execute(
        "UPDATE couriers SET available_today = true, availability_date = ("
        "SELECT COALESCE("
        "MIN(a.date) FILTER (WHERE a.date >= CURRENT_DATE), MAX(a.date)) "
        "FROM courier_availability a WHERE a.courier_id = couriers.id) "
        "WHERE EXISTS (SELECT 1 FROM courier_availability a WHERE a.courier_id = couriers.id)"
    )
    op.drop_table("courier_availability")
