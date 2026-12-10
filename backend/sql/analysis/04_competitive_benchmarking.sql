-- BQ13: Historical revenue ranking changes

WITH ranking_history AS (

    SELECT
        ticker,
        company_name,
        fiscal_year,
        revenue,
        revenue_rank,

        LAG(revenue_rank) OVER (
            PARTITION BY ticker
            ORDER BY fiscal_year
        ) AS previous_revenue_rank,

        LAG(fiscal_year) OVER (
            PARTITION BY ticker
            ORDER BY fiscal_year
        ) AS previous_year

    FROM analytics.vw_company_rankings

),

ranking_changes AS (

    SELECT
        *,

        CASE
            WHEN previous_year = fiscal_year - 1
            THEN previous_revenue_rank - revenue_rank
        END AS rank_change

    FROM ranking_history

)

SELECT
    ticker,
    fiscal_year,

    ROUND(revenue / 1000000000, 2)
        AS revenue_billions,

    revenue_rank,
    previous_revenue_rank,
    rank_change,

    CASE
        WHEN rank_change IS NULL
            THEN 'Insufficient history'
        WHEN rank_change > 0
            THEN 'Improved'
        WHEN rank_change < 0
            THEN 'Declined'
        ELSE 'Unchanged'
    END AS ranking_status

FROM ranking_changes

ORDER BY ticker, fiscal_year;

-- BQ14: Operating margin peer benchmarking

WITH peer_benchmark AS (

    SELECT
        ticker,
        company_name,
        fiscal_year,
        operating_margin_pct,

        AVG(operating_margin_pct) OVER (
            PARTITION BY fiscal_year
        ) AS peer_avg_margin_pct

    FROM analytics.vw_financial_kpis

)

SELECT
    ticker,
    company_name,
    fiscal_year,

    ROUND(operating_margin_pct, 2)
        AS operating_margin_pct,

    ROUND(peer_avg_margin_pct, 2)
        AS peer_avg_margin_pct,

    ROUND(
        operating_margin_pct - peer_avg_margin_pct,
        2
    ) AS margin_gap_pp,

    CASE
        WHEN operating_margin_pct > peer_avg_margin_pct
            THEN 'Above peer average'
        WHEN operating_margin_pct < peer_avg_margin_pct
            THEN 'Below peer average'
        ELSE 'At peer average'
    END AS benchmark_status

FROM peer_benchmark

ORDER BY fiscal_year DESC,
         margin_gap_pp DESC,
         ticker;

-- BQ15: Share of combined peer revenue

WITH peer_revenue AS (

    SELECT
        ticker,
        company_name,
        fiscal_year,
        revenue,

        SUM(revenue) OVER (
            PARTITION BY fiscal_year
        ) AS total_peer_revenue

    FROM analytics.vw_financial_base

)

SELECT
    ticker,
    company_name,
    fiscal_year,

    ROUND(revenue / 1000000000, 2)
        AS revenue_billions,

    ROUND(total_peer_revenue / 1000000000, 2)
        AS total_peer_revenue_billions,

    ROUND(
        revenue / NULLIF(total_peer_revenue, 0) * 100,
        2
    ) AS peer_revenue_share_pct

FROM peer_revenue

ORDER BY fiscal_year DESC,
         peer_revenue_share_pct DESC,
         ticker;

-- Validation: Annual peer revenue share totals

WITH revenue_shares AS (

    SELECT
        fiscal_year,

        revenue / NULLIF(
            SUM(revenue) OVER (
                PARTITION BY fiscal_year
            ), 0
        ) * 100 AS revenue_share_pct

    FROM analytics.vw_financial_base

)

SELECT
    fiscal_year,
    COUNT(*) AS company_count,

    ROUND(SUM(revenue_share_pct), 6)
        AS total_revenue_share_pct,

    CASE
        WHEN COUNT(*) = 5
            AND ABS(SUM(revenue_share_pct) - 100)
                < 0.000001
        THEN 'PASS'
        ELSE 'FAIL'
    END AS validation_status

FROM revenue_shares

GROUP BY fiscal_year

ORDER BY fiscal_year;
