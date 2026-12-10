-- BQ16: Negative free cash flow periods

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

    risk_level

FROM analytics.vw_financial_risk_monitoring

WHERE negative_fcf_flag = 1

ORDER BY free_cash_flow ASC;

-- BQ17: Significant operating margin deterioration

SELECT
    ticker,
    company_name,
    fiscal_year,

    ROUND(previous_operating_margin_pct, 2)
        AS previous_margin_pct,

    ROUND(operating_margin_pct, 2)
        AS current_margin_pct,

    ROUND(operating_margin_change_pp, 2)
        AS margin_change_pp,

    ROUND(revenue_growth_pct, 2)
        AS revenue_growth_pct,

    ROUND(operating_income_growth_pct, 2)
        AS operating_income_growth_pct,

    risk_level

FROM analytics.vw_financial_risk_monitoring

WHERE margin_deterioration_flag = 1

ORDER BY operating_margin_change_pp ASC;

-- BQ18: Exceptional revenue growth

SELECT
    ticker,
    company_name,
    fiscal_year,

    ROUND(previous_revenue / 1000000000, 2)
        AS previous_revenue_billions,

    ROUND(revenue / 1000000000, 2)
        AS current_revenue_billions,

    ROUND(revenue_growth_pct, 2)
        AS revenue_growth_pct,

    ROUND(operating_income_growth_pct, 2)
        AS operating_income_growth_pct,

    ROUND(operating_margin_pct, 2)
        AS operating_margin_pct

FROM analytics.vw_financial_risk_monitoring

WHERE exceptional_growth_flag = 1

ORDER BY revenue_growth_pct DESC;

-- BQ19: Comprehensive financial warning analysis

SELECT
    ticker,
    company_name,
    fiscal_year,

    risk_flag_count,
    evaluated_risk_rules,
    risk_assessment_coverage,
    risk_level,

    CONCAT_WS(
        ', ',

        CASE WHEN revenue_contraction_flag = 1
            THEN 'Revenue contraction' END,

        CASE WHEN operating_income_contraction_flag = 1
            THEN 'Operating income contraction' END,

        CASE WHEN margin_deterioration_flag = 1
            THEN 'Margin deterioration' END,

        CASE WHEN negative_fcf_flag = 1
            THEN 'Negative free cash flow' END,

        CASE WHEN high_capex_flag = 1
            THEN 'High capital intensity' END,

        CASE WHEN weak_cash_conversion_flag = 1
            THEN 'Weak cash conversion' END,

        CASE WHEN net_loss_flag = 1
            THEN 'Net loss' END

    ) AS triggered_warnings,

    exceptional_growth_flag

FROM analytics.vw_financial_risk_monitoring

ORDER BY
    risk_flag_count DESC,
    fiscal_year DESC,
    ticker;

-- Company-level financial warning summary

SELECT
    ticker,
    company_name,

    COUNT(*) AS years_analyzed,

    SUM(risk_flag_count)
        AS total_warning_signals,

    SUM(evaluated_risk_rules)
        AS total_evaluated_rules,

    COUNT(*) FILTER (
        WHERE risk_level = 'HIGH'
    ) AS high_risk_years,

    COUNT(*) FILTER (
        WHERE risk_level = 'MODERATE'
    ) AS moderate_risk_years,

    COUNT(*) FILTER (
        WHERE risk_level = 'LOW'
    ) AS low_risk_years,

    COUNT(*) FILTER (
        WHERE risk_assessment_coverage = 'PARTIAL'
    ) AS partial_coverage_years,

    COUNT(*) FILTER (
        WHERE exceptional_growth_flag = 1
    ) AS exceptional_growth_years,

    ROUND(
        SUM(risk_flag_count)::NUMERIC
        / NULLIF(SUM(evaluated_risk_rules), 0)
        * 100,
        2
    ) AS warning_trigger_rate_pct

FROM analytics.vw_financial_risk_monitoring

GROUP BY ticker, company_name

ORDER BY warning_trigger_rate_pct DESC, ticker;

-- Annual financial warning distribution

SELECT
    fiscal_year,
    risk_level,
    COUNT(*) AS company_count,

    SUM(risk_flag_count)
        AS total_warning_signals

FROM analytics.vw_financial_risk_monitoring

GROUP BY fiscal_year, risk_level

ORDER BY fiscal_year, risk_level;

-- Validation: Financial warning counts

SELECT
    COUNT(*) AS total_records,

    COUNT(*) FILTER (
        WHERE risk_flag_count < 0
           OR risk_flag_count > evaluated_risk_rules
           OR evaluated_risk_rules > 7
           OR risk_flag_count IS NULL
           OR evaluated_risk_rules IS NULL
    ) AS invalid_records,

    CASE
        WHEN COUNT(*) = 25
         AND COUNT(*) FILTER (
            WHERE risk_flag_count < 0
               OR risk_flag_count > evaluated_risk_rules
               OR evaluated_risk_rules > 7
               OR risk_flag_count IS NULL
               OR evaluated_risk_rules IS NULL
         ) = 0
        THEN 'PASS'
        ELSE 'FAIL'
    END AS validation_status

FROM analytics.vw_financial_risk_monitoring;
