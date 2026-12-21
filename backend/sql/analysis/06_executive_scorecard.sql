-- BQ20: Executive financial performance scorecard

SELECT
    r.ticker,
    r.company_name,
    r.fiscal_year,

    ROUND(r.revenue / 1000000000.0, 2)
        AS revenue_billions,

    ROUND(r.revenue_growth_pct, 2)
        AS revenue_growth_pct,

    ROUND(r.operating_income / 1000000000.0, 2)
        AS operating_income_billions,

    ROUND(r.operating_margin_pct, 2)
        AS operating_margin_pct,

    ROUND(r.net_income / 1000000000.0, 2)
        AS net_income_billions,

    ROUND(r.net_profit_margin_pct, 2)
        AS net_profit_margin_pct,

    ROUND(r.operating_cash_flow / 1000000000.0, 2)
        AS operating_cash_flow_billions,

    ROUND(r.capital_expenditure / 1000000000.0, 2)
        AS capex_billions,

    ROUND(r.free_cash_flow / 1000000000.0, 2)
        AS free_cash_flow_billions,

    ROUND(r.fcf_margin_pct, 2)
        AS fcf_margin_pct,

    ROUND(r.capex_intensity_pct, 2)
        AS capex_intensity_pct,

    ROUND(r.cash_conversion_ratio, 2)
        AS cash_conversion_ratio,

    k.revenue_rank,
    k.operating_margin_rank,
    k.fcf_rank,

    r.risk_flag_count,
    r.evaluated_risk_rules,
    r.risk_level,
    r.risk_assessment_coverage,
    r.exceptional_growth_flag,

    r.source_url

FROM analytics.vw_financial_risk_monitoring AS r

JOIN analytics.vw_company_rankings AS k
    ON r.filing_id = k.filing_id

WHERE r.fiscal_year = 2025

ORDER BY k.revenue_rank, r.ticker;

