
CREATE OR REPLACE VIEW analytics.vw_financial_risk_monitoring AS

WITH historical_data AS (

    SELECT
        k.*,

        LAG(operating_margin_pct) OVER (
            PARTITION BY company_id
            ORDER BY fiscal_year
        ) AS previous_operating_margin_pct

    FROM analytics.vw_financial_kpis AS k

),

risk_flags AS (

    SELECT
        h.*,

        CASE
            WHEN previous_fiscal_year = fiscal_year - 1
            THEN operating_margin_pct
                 - previous_operating_margin_pct
        END AS operating_margin_change_pp,

        -- FR01: Revenue contraction

        CASE
            WHEN revenue_growth_pct IS NULL THEN NULL
            WHEN revenue_growth_pct < 0 THEN 1
            ELSE 0
        END AS revenue_contraction_flag,

        -- FR02: Operating income contraction

        CASE
            WHEN operating_income_growth_pct IS NULL THEN NULL
            WHEN operating_income_growth_pct < 0 THEN 1
            ELSE 0
        END AS operating_income_contraction_flag,

        -- FR03: Operating margin deterioration

        CASE
            WHEN previous_fiscal_year IS NULL
                OR previous_fiscal_year <> fiscal_year - 1
                OR previous_operating_margin_pct IS NULL
            THEN NULL
            WHEN operating_margin_pct
                 - previous_operating_margin_pct <= -5
            THEN 1
            ELSE 0
        END AS margin_deterioration_flag,

        -- FR04: Negative free cash flow

        CASE
            WHEN free_cash_flow < 0 THEN 1
            ELSE 0
        END AS negative_fcf_flag,

        -- FR05: High capital intensity

        CASE
            WHEN capex_intensity_pct > 20 THEN 1
            ELSE 0
        END AS high_capex_flag,

        -- FR06: Weak cash conversion

        CASE
            WHEN cash_conversion_ratio IS NULL THEN NULL
            WHEN cash_conversion_ratio < 0.8 THEN 1
            ELSE 0
        END AS weak_cash_conversion_flag,

        -- FR07: Exceptional growth (informational)

        CASE
            WHEN revenue_growth_pct IS NULL THEN NULL
            WHEN revenue_growth_pct > 100 THEN 1
            ELSE 0
        END AS exceptional_growth_flag,

        -- FR08: Net loss

        CASE
            WHEN net_income < 0 THEN 1
            ELSE 0
        END AS net_loss_flag

    FROM historical_data AS h

),

risk_summary AS (

    SELECT
        r.*,

        COALESCE(revenue_contraction_flag, 0)
        + COALESCE(operating_income_contraction_flag, 0)
        + COALESCE(margin_deterioration_flag, 0)
        + negative_fcf_flag
        + high_capex_flag
        + COALESCE(weak_cash_conversion_flag, 0)
        + net_loss_flag
        AS risk_flag_count,

        NUM_NONNULLS(
            revenue_contraction_flag,
            operating_income_contraction_flag,
            margin_deterioration_flag,
            negative_fcf_flag,
            high_capex_flag,
            weak_cash_conversion_flag,
            net_loss_flag
        ) AS evaluated_risk_rules

    FROM risk_flags AS r

)

SELECT
    s.*,

    CASE
        WHEN risk_flag_count >= 3 THEN 'HIGH'
        WHEN risk_flag_count >= 1 THEN 'MODERATE'
        WHEN evaluated_risk_rules < 7 THEN 'INSUFFICIENT DATA'
        ELSE 'LOW'
    END AS risk_level,

    CASE
        WHEN evaluated_risk_rules = 7 THEN 'COMPLETE'
        ELSE 'PARTIAL'
    END AS risk_assessment_coverage

FROM risk_summary AS s;
