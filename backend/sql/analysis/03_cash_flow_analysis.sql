-- BQ09: Annual operating cash flow comparison

SELECT
    ticker,
    company_name,
    fiscal_year,

    ROUND(operating_cash_flow / 1000000000, 2)
        AS operating_cash_flow_billions,

    ROUND(operating_cash_flow_margin_pct, 2)
        AS ocf_margin_pct,

    DENSE_RANK() OVER (
        PARTITION BY fiscal_year
        ORDER BY operating_cash_flow DESC
    ) AS ocf_rank

FROM analytics.vw_financial_kpis

ORDER BY fiscal_year DESC, ocf_rank, ticker;

-- BQ10: Free cash flow performance

SELECT
    ticker,
    company_name,
    fiscal_year,

    ROUND(operating_cash_flow / 1000000000, 2)
        AS operating_cash_flow_billions,

    ROUND(capital_expenditure / 1000000000, 2)
        AS capex_billions,

    ROUND(free_cash_flow / 1000000000, 2)
        AS free_cash_flow_billions,

    ROUND(fcf_margin_pct, 2)
        AS fcf_margin_pct,

    fcf_rank,

    CASE
        WHEN free_cash_flow < 0
            THEN 'Negative FCF'
        WHEN free_cash_flow = 0
            THEN 'Break-even FCF'
        ELSE 'Positive FCF'
    END AS cash_flow_status

FROM analytics.vw_company_rankings

ORDER BY fiscal_year DESC, fcf_rank, ticker;

-- BQ11: Capital expenditure intensity

SELECT
    ticker,
    company_name,
    fiscal_year,

    ROUND(revenue / 1000000000, 2)
        AS revenue_billions,

    ROUND(capital_expenditure / 1000000000, 2)
        AS capex_billions,

    ROUND(capex_intensity_pct, 2)
        AS capex_intensity_pct,

    ROUND(
        capital_expenditure
        / NULLIF(operating_cash_flow, 0) * 100,
        2
    ) AS capex_to_ocf_pct,

    DENSE_RANK() OVER (
        PARTITION BY fiscal_year
        ORDER BY capex_intensity_pct DESC
    ) AS capex_intensity_rank,

    CASE
        WHEN capex_intensity_pct > 20
            THEN 'High capital intensity'
        WHEN capex_intensity_pct >= 10
            THEN 'Moderate capital intensity'
        ELSE 'Low capital intensity'
    END AS capital_intensity_status

FROM analytics.vw_financial_kpis

ORDER BY fiscal_year DESC,
         capex_intensity_rank,
         ticker;

-- BQ12: Earnings-to-cash conversion

SELECT
    ticker,
    company_name,
    fiscal_year,

    ROUND(net_income / 1000000000, 2)
        AS net_income_billions,

    ROUND(operating_cash_flow / 1000000000, 2)
        AS operating_cash_flow_billions,

    ROUND(cash_conversion_ratio, 2)
        AS cash_conversion_ratio,

    CASE
        WHEN cash_conversion_ratio IS NULL
            THEN 'Not applicable'
        WHEN cash_conversion_ratio >= 1
            THEN 'Cash flow covers earnings'
        WHEN cash_conversion_ratio >= 0.8
            THEN 'Below earnings'
        ELSE 'Weak cash conversion'
    END AS cash_conversion_status

FROM analytics.vw_financial_kpis

ORDER BY fiscal_year DESC,
         cash_conversion_ratio DESC NULLS LAST,
         ticker;
