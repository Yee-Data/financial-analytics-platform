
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
    ON f.company_id = c.company_id;

