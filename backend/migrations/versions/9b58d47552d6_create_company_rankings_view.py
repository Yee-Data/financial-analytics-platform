"""create company rankings view

Revision ID: 9b58d47552d6
Revises: 1ea90897675c
Create Date: 2026-12-10 18:57:49.283440

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '9b58d47552d6'
down_revision: Union[str, Sequence[str], None] = '1ea90897675c'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None



def upgrade() -> None:

    op.execute("""
        CREATE OR REPLACE VIEW analytics.vw_company_rankings AS

        SELECT
            k.*,

            DENSE_RANK() OVER (
                PARTITION BY fiscal_year
                ORDER BY revenue DESC
            ) AS revenue_rank,

            CASE
                WHEN revenue_growth_pct IS NOT NULL
                THEN DENSE_RANK() OVER (
                    PARTITION BY fiscal_year
                    ORDER BY revenue_growth_pct DESC NULLS LAST
                )
            END AS revenue_growth_rank,

            DENSE_RANK() OVER (
                PARTITION BY fiscal_year
                ORDER BY operating_income DESC
            ) AS operating_income_rank,

            DENSE_RANK() OVER (
                PARTITION BY fiscal_year
                ORDER BY operating_margin_pct DESC
            ) AS operating_margin_rank,

            DENSE_RANK() OVER (
                PARTITION BY fiscal_year
                ORDER BY net_income DESC
            ) AS net_income_rank,

            DENSE_RANK() OVER (
                PARTITION BY fiscal_year
                ORDER BY net_profit_margin_pct DESC
            ) AS net_margin_rank,

            DENSE_RANK() OVER (
                PARTITION BY fiscal_year
                ORDER BY free_cash_flow DESC
            ) AS fcf_rank,

            DENSE_RANK() OVER (
                PARTITION BY fiscal_year
                ORDER BY fcf_margin_pct DESC
            ) AS fcf_margin_rank

        FROM analytics.vw_financial_kpis AS k;
    """)

    op.execute("""
        REVOKE ALL ON analytics.vw_company_rankings
        FROM PUBLIC, anon, authenticated
    """)


def downgrade() -> None:

    op.execute("""
        DROP VIEW analytics.vw_company_rankings
    """)
