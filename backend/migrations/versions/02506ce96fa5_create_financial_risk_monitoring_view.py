"""create financial risk monitoring view

Revision ID: 02506ce96fa5
Revises: 9b58d47552d6
Create Date: 2026-12-10 19:01:12.793683

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from pathlib import Path

# revision identifiers, used by Alembic.
revision: str = '02506ce96fa5'
down_revision: Union[str, Sequence[str], None] = '9b58d47552d6'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None



def upgrade() -> None:

    sql_path = (
        Path(__file__).resolve().parents[2]
        / "sql"
        / "views"
        / "04_financial_risk_monitoring.sql"
    )

    sql = sql_path.read_text(encoding="utf-8-sig")

    op.execute(sql)

    op.execute("""
        REVOKE ALL
        ON analytics.vw_financial_risk_monitoring
        FROM PUBLIC, anon, authenticated
    """)


def downgrade() -> None:

    op.execute("""
        DROP VIEW analytics.vw_financial_risk_monitoring
    """)

