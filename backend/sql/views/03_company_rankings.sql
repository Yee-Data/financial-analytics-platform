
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
