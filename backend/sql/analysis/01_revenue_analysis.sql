-- BQ01: Annual revenue leaders

SELECT
    fiscal_year,
    ticker,
    company_name,
    ROUND(revenue / 1000000000, 2)
        AS revenue_billions,
    revenue_rank
FROM analytics.vw_company_rankings
WHERE revenue_rank = 1
ORDER BY fiscal_year;

-- BQ02: Historical revenue trends

SELECT
    ticker,
    fiscal_year,
    ROUND(revenue / 1000000000, 2)
        AS revenue_billions,
    ROUND(previous_revenue / 1000000000, 2)
        AS previous_revenue_billions,
    ROUND(
        (revenue - previous_revenue)
        / 1000000000, 2
    ) AS revenue_change_billions,
    ROUND(revenue_growth_pct, 2)
        AS revenue_growth_pct
FROM analytics.vw_financial_kpis
ORDER BY ticker, fiscal_year;

-- BQ03: Revenue CAGR analysis

WITH revenue_endpoints AS (

    SELECT
        ticker,
        company_name,

        MIN(fiscal_year) AS start_year,
        MAX(fiscal_year) AS end_year,

        COUNT(DISTINCT fiscal_year)
            AS years_available,

        MAX(
            CASE
                WHEN fiscal_year = 2021
                THEN revenue
            END
        ) AS beginning_revenue,

        MAX(
            CASE
                WHEN fiscal_year = 2025
                THEN revenue
            END
        ) AS ending_revenue

    FROM analytics.vw_financial_base

    WHERE fiscal_year BETWEEN 2021 AND 2025

    GROUP BY ticker, company_name

),

growth_analysis AS (

    SELECT
        *,

        CASE
            WHEN beginning_revenue > 0
                AND ending_revenue > 0
                AND years_available = 5
                AND end_year - start_year = 4
            THEN (
                POWER(
                    ending_revenue
                    / beginning_revenue,
                    1.0 / (end_year - start_year)
                ) - 1
            ) * 100
        END AS revenue_cagr_pct

    FROM revenue_endpoints

)

SELECT
    ticker,
    company_name,
    start_year,
    end_year,

    ROUND(beginning_revenue / 1000000000, 2)
        AS beginning_revenue_billions,

    ROUND(ending_revenue / 1000000000, 2)
        AS ending_revenue_billions,

    ROUND(
        (ending_revenue - beginning_revenue)
        / NULLIF(beginning_revenue, 0) * 100,
        2
    ) AS total_growth_pct,

    ROUND(revenue_cagr_pct, 2)
        AS revenue_cagr_pct,

    CASE
        WHEN revenue_cagr_pct IS NOT NULL
        THEN DENSE_RANK() OVER (
            ORDER BY revenue_cagr_pct DESC NULLS LAST
        )
    END AS cagr_rank

FROM growth_analysis

ORDER BY cagr_rank NULLS LAST, ticker;

-- BQ04: Revenue contraction periods

SELECT
    ticker,
    company_name,
    fiscal_year,

    ROUND(previous_revenue / 1000000000, 2)
        AS previous_revenue_billions,

    ROUND(revenue / 1000000000, 2)
        AS current_revenue_billions,

    ROUND(
        (previous_revenue - revenue)
        / 1000000000, 2
    ) AS revenue_decline_billions,

    ROUND(revenue_growth_pct, 2)
        AS revenue_growth_pct

FROM analytics.vw_financial_kpis

WHERE revenue_growth_pct < 0

ORDER BY revenue_growth_pct ASC;

