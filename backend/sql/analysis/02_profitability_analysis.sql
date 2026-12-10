-- BQ05: Annual operating income leaders

SELECT
    fiscal_year,
    ticker,
    company_name,
    ROUND(revenue / 1000000000, 2)
        AS revenue_billions,
    ROUND(operating_income / 1000000000, 2)
        AS operating_income_billions,
    ROUND(operating_margin_pct, 2)
        AS operating_margin_pct,
    operating_income_rank

FROM analytics.vw_company_rankings

WHERE operating_income_rank = 1

ORDER BY fiscal_year, ticker;

-- BQ06: FY2025 operating margin comparison

SELECT
    ticker,
    company_name,
    fiscal_year,

    ROUND(revenue / 1000000000, 2)
        AS revenue_billions,

    ROUND(operating_income / 1000000000, 2)
        AS operating_income_billions,

    ROUND(operating_margin_pct, 2)
        AS operating_margin_pct,

    operating_margin_rank

FROM analytics.vw_company_rankings

WHERE fiscal_year = 2025

ORDER BY operating_margin_rank, ticker;

-- BQ07: Historical operating margin trends

WITH margin_history AS (

    SELECT
        ticker,
        company_name,
        fiscal_year,
        operating_margin_pct,

        LAG(operating_margin_pct) OVER (
            PARTITION BY ticker
            ORDER BY fiscal_year
        ) AS previous_margin_pct,

        LAG(fiscal_year) OVER (
            PARTITION BY ticker
            ORDER BY fiscal_year
        ) AS previous_year

    FROM analytics.vw_financial_kpis

),

margin_changes AS (

    SELECT
        *,

        CASE
            WHEN previous_year = fiscal_year - 1
            THEN operating_margin_pct
                 - previous_margin_pct
        END AS margin_change_pp

    FROM margin_history

)

SELECT
    ticker,
    fiscal_year,

    ROUND(operating_margin_pct, 2)
        AS operating_margin_pct,

    ROUND(previous_margin_pct, 2)
        AS previous_margin_pct,

    ROUND(margin_change_pp, 2)
        AS margin_change_pp,

    CASE
        WHEN margin_change_pp IS NULL
            THEN 'Insufficient history'
        WHEN margin_change_pp >= 5
            THEN 'Significant improvement'
        WHEN margin_change_pp <= -5
            THEN 'Significant deterioration'
        WHEN margin_change_pp > 0
            THEN 'Improvement'
        WHEN margin_change_pp < 0
            THEN 'Deterioration'
        ELSE 'Stable'
    END AS margin_status

FROM margin_changes

ORDER BY ticker, fiscal_year;

-- BQ08: FY2025 net profitability comparison

SELECT
    ticker,
    company_name,
    fiscal_year,

    ROUND(revenue / 1000000000, 2)
        AS revenue_billions,

    ROUND(net_income / 1000000000, 2)
        AS net_income_billions,

    ROUND(operating_margin_pct, 2)
        AS operating_margin_pct,

    ROUND(net_profit_margin_pct, 2)
        AS net_profit_margin_pct,

    ROUND(
        net_profit_margin_pct
        - operating_margin_pct, 2
    ) AS margin_difference_pp,

    net_margin_rank

FROM analytics.vw_company_rankings

WHERE fiscal_year = 2025

ORDER BY net_margin_rank, ticker;