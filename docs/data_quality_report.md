# Financial Data Quality & Governance Report

## 1. Executive Summary

The AI-Powered Financial and Business Performance Analytics Platform implements a multi-layered data validation framework to support reliable financial analysis, reproducibility and auditability.

The framework processes annual SEC 10-K filings from five major technology companies across fiscal years 2021–2025.

## 2. Dataset Overview

| Attribute | Value |
|---|---|
| Data source | SEC EDGAR |
| Filing type | 10-K |
| Companies | AAPL, MSFT, NVDA, AMZN, GOOGL |
| Fiscal years | 2021–2025 |
| Source filings | 25 |
| Financial records | 25 |
| Financial metrics per record | 5 |
| Total extracted metrics | 125 |
| Extraction completeness | 100% |
| Reporting currency | USD |

## 3. Financial Metrics

- Revenue
- Operating income
- Net income
- Operating cash flow
- Capital expenditure

Financial values are standardized into actual USD amounts using XBRL scale and sign attributes.

Capital expenditure is represented as positive gross cash expenditure on productive assets. Depending on the company, this may include intangible assets.

## 4. Data Validation Framework

| Validation layer | Controls or tests | Status |
|---|---:|---|
| Structural validation | 14 | Passed |
| Financial reconciliation | 25 | User-confirmed completion |
| Financial quality validation | 240 | Passed with warnings |
| Automated regression testing | 55 expected | User-confirmed completion |
| Data lineage validation | 1,250 expected | User-confirmed completion |

Final regression and lineage counts should be confirmed against execution logs.

### 4.1 Structural Validation

Structural controls verify dataset completeness, uniqueness, numeric validity, currency consistency, company coverage and evidence coverage.

### 4.2 Financial Reconciliation

The FY2025 financial metrics are compared against manually collected reference values from SEC filing disclosures.

The reference dataset covers 25 of the 125 extracted financial metrics, representing 20% of the dataset.

### 4.3 Financial Quality Validation

| Metric | Result |
|---|---:|
| Total checks | 240 |
| Passed checks | 230 |
| Warnings | 10 |
| Hard failures | 0 |
| Check pass rate | 95.83% |
| Quality gate | PASSED |

Warnings identify unusual financial performance and do not automatically indicate incorrect data.

### 4.4 Automated Regression Testing

The test suite covers numeric normalization, XBRL metric extraction, context filtering, fiscal period resolution, currency identification, exception handling and real filing integration testing.

### 4.5 Data Lineage

Metric-level extraction evidence preserves:

- Filing accession number
- Company ticker and fiscal year
- Source URL and local file path
- XBRL tag
- Context identifier
- Currency unit reference
- Raw financial value
- Scale and sign
- XBRL fact identifier
- Normalized source value

## 5. Financial Anomaly Register

| Company | Fiscal year | Anomaly | Observed value |
|---|---:|---|---:|
| AMZN | 2021 | Negative free cash flow | -$14.726B |
| AMZN | 2022 | Negative free cash flow | -$16.893B |
| AMZN | 2023 | Operating income growth | 200.88% |
| NVDA | 2022 | Operating income growth | 121.56% |
| NVDA | 2024 | Revenue growth | 125.85% |
| NVDA | 2024 | Operating income growth | 680.59% |
| NVDA | 2025 | Revenue growth | 114.20% |
| NVDA | 2025 | Operating income growth | 147.04% |

The ten warnings represent eight distinct financial signals because two cash flow controls detect equivalent conditions.

Historical anomalies require additional independent source verification.

## 6. Data Governance Policies

1. Preserve original SEC filings without modification.
2. Retain source-level extraction evidence.
3. Use accession numbers as filing identifiers.
4. Preserve fiscal reporting periods independently of filing dates.
5. Exclude dimensional facts from consolidated financial metrics.
6. Represent missing financial values as null rather than zero.
7. Reject conflicting financial facts.
8. Standardize financial amounts using decimal arithmetic.
9. Separate hard validation failures from financial warnings.
10. Prevent warehouse loading when mandatory quality gates fail.

The final policy will be enforced through