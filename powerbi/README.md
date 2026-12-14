# Financial Intelligence Platform — Power BI

## Overview

An interactive financial analytics report designed to evaluate business performance, profitability, cash flow, competitive positioning, and financial risk across five major technology companies.

## Dataset

- Source: SEC EDGAR 10-K annual filings
- Companies: Apple, Amazon, Alphabet, Microsoft, NVIDIA
- Fiscal years: 2021–2025
- Financial records: 25
- Financial metrics extracted: 125
- Currency: USD

## Technical Architecture

- PostgreSQL warehouse hosted on Supabase
- Read-only database access
- Power BI Import mode
- Power Query transformations
- Dimensional semantic model
- DAX-based financial calculations
- SQL-based financial risk classification

## Semantic Model

The model consists of:

- `DimCompany`: Company information
- `DimFiscalYear`: Fiscal year dimension
- `FinancialPerformance`: Financial metrics and risk indicators
- `FinancialMeasures`: Dedicated DAX measures table

The dimension tables use active one-to-many relationships with single-direction filtering.

## Report Pages

### 1. Executive Overview

Revenue, operating income, net income, free cash flow, operating margin, revenue growth, and historical revenue trends.

### 2. Growth & Profitability

Revenue growth, operating margin trends, net profit margin, revenue CAGR, and company profitability benchmarking.

### 3. Cash Flow & Benchmarking

Operating cash flow, capital expenditure, free cash flow, cash conversion, capital intensity, and competitive rankings.

### 4. Financial Risk Monitoring

Rule-based financial risk classifications, triggered risk indicators, assessment coverage, and financial risk scorecards.

## Financial Methodology

- Revenue growth is calculated using consecutive fiscal years.
- Revenue CAGR covers FY2021–2025 using four annual growth periods.
- Free cash flow equals operating cash flow minus gross capital expenditure.
- Aggregate margins are calculated using aggregate financial amounts rather than averaging company margins.
- Missing historical comparisons are represented as blank values.
- Financial rankings reflect the selected peer group.

## Limitations

- Analysis is restricted to five companies and five fiscal years.
- Fiscal year-end dates differ across companies.
- Standardized free cash flow may differ from company-reported adjusted free cash flow.
- Risk classifications are rule-based analytical indicators, not credit ratings or investment recommendations.
- FY2021 has incomplete year-over-year assessment coverage.
- Historical financial restatements are outside the current project scope.


## Dashboard Previews

### Executive Overview

![Executive Overview](screenshots/01_executive_overview.png)

### Growth & Profitability

![Growth and Profitability](screenshots/02_growth_profitability.png)

### Cash Flow & Competitive Benchmarking

![Cash Flow and Benchmarking](screenshots/03_cashflow_benchmarking.png)

### Financial Risk Monitoring

![Financial Risk Monitoring](screenshots/04_financial_risk_monitoring.png)
