"""Add unique KPI period index

Revision ID: a8255b65949d
Revises: 795f0f2c0e56
Create Date: 2026-12-16 12:50:31.037962

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'a8255b65949d'
down_revision: Union[str, Sequence[str], None] = '795f0f2c0e56'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_index(
        "uq_kpis_metric_period",
        "kpis",
        ["metric_id", "kpi_start", "kpi_finish"],
        unique=True,
    )


def downgrade() -> None:
    op.drop_index("uq_kpis_metric_period", table_name="kpis")
