
from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0006"
down_revision: str | None = "0005"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

FK_NAME = "fk_trips_depot_id_depots"


def upgrade() -> None:
    op.add_column("trips", sa.Column("depot_id", sa.Integer(), nullable=True))
    op.execute("UPDATE trips SET depot_id = (SELECT MIN(id) FROM depots)")
    op.alter_column("trips", "depot_id", nullable=False)
    op.create_foreign_key(op.f(FK_NAME), "trips", "depots", ["depot_id"], ["id"])


def downgrade() -> None:
    op.drop_constraint(op.f(FK_NAME), "trips", type_="foreignkey")
    op.drop_column("trips", "depot_id")
