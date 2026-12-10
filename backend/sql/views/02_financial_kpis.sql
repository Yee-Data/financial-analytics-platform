
CREATE OR REPLACE VIEW analytics.vw_financial_kpis AS

WITH historical_data AS (

    SELECT
        b.*,

        LAG(fiscal_year) OVER company_history
            AS previous_fiscal_year,

        LAG(revenue) OVER company_history
            AS previous_revenue,

        LAG(operating_income) OVER company_history
            AS previous_operating_income,

        LAG(net_income) OVER company_history
            AS previous_net_income

    FROM analytics.vw_financial_base AS b

    WINDOW company_history AS (
        PARTITION BY company_id
        ORDER BY fiscal_year
    )

)

SELECT
    h.*,

    -- Growth metrics

    CASE
        WHEN previous_fiscal_year = fiscal_year - 1
             AND previous_revenue > 0
        THEN
            (revenue - previous_revenue)
            / NULLIF(previous_revenue, 0) * 100
    END AS revenue_growth_pct,

    CASE
        WHEN previous_fiscal_year = fiscal_year - 1
             AND previous_operating_income > 0
        THEN
            (operating_income - previous_operating_income)
            / NULLIF(previous_operating_income, 0) * 100
    END AS operating_income_growth_pct,

    CASE
        WHEN previous_fiscal_year = fiscal_year - 1
             AND previous_net_income > 0
        THEN
            (net_income - previous_net_income)
            / NULLIF(previous_net_income, 0) * 100
    END AS net_income_growth_pct,

    -- Profitability metrics

    operating_income
        / NULLIF(revenue, 0) * 100
        AS operating_margin_pct,

    net_income
        / NULLIF(revenue, 0) * 100
        AS net_profit_margin_pct,

    -- Cash flow metrics

    free_cash_flow
        / NULLIF(revenue, 0) * 100
        AS fcf_margin_pct,

    operating_cash_flow
        / NULLIF(revenue, 0) * 100
        AS operating_cash_flow_margin_pct,

    -- Investment metrics

    capital_expenditure
        / NULLIF(revenue, 0) * 100
        AS capex_intensity_pct,

    -- Earnings quality

    CASE
        WHEN net_income > 0
        THEN operating_cash_flow
            / NULLIF(net_income, 0)
    END AS cash_conversion_ratio

FROM historical_data AS h;
