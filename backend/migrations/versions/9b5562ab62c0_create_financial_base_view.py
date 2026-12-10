"""create financial base view

Revision ID: 9b5562ab62c0
Revises: 2fa086a2f0f4
Create Date: 2026-12-10 18:46:33.726879

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '9b5562ab62c0'
down_revision: Union[str, Sequence[str], None] = '2fa086a2f0f4'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None



def upgrade() -> None:
    op.execute("""
        CREATE OR REPLACE VIEW analytics.vw_financial_base AS
        SELECT
            c.company_id,
            c.ticker,
            c.company_name,
            c.cik,
            f.filing_id,
            f.fiscal_year,
            f.period_start,
            f.report_date,
            f.filing_date,
            f.accession_number,
            p.revenue,
            p.operating_income,
            p.net_income,
            p.operating_cash_flow,
            p.capital_expenditure,
            p.operating_cash_flow - p.capital_expenditure
                AS free_cash_flow,
            p.currency,
            p.extracted_at,
            f.source_url
        FROM analytics.fact_financial_performance AS p
        INNER JOIN analytics.dim_filing AS f
            ON p.filing_id = f.filing_id
        INNER JOIN analytics.dim_company AS c
            ON f.company_id = c.company_id
    """)

    op.execute("""
        REVOKE ALL ON analytics.vw_financial_base
        FROM PUBLIC, anon, authenticated
    """)


def downgrade() -> None:
    op.execute("""
        DROP VIEW analytics.vw_financial_base
    """)

