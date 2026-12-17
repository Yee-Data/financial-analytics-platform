# Financial Risk Monitoring Methodology

## Objective

The financial risk monitoring component provides a transparent, rule-based screening framework for identifying potential financial performance concerns across company-year observations.

It is implemented in PostgreSQL through the `analytics.vw_financial_risk_monitoring` view and visualized in Power BI.

## Risk Rules

| Rule ID | Indicator | Trigger condition |
|---|---|---|
| FR01 | Revenue contraction | Negative year-over-year revenue growth |
| FR02 | Operating income contraction | Negative year-over-year operating income growth |
| FR03 | Operating margin deterioration | Decline of at least five percentage points compared with the preceding fiscal year |
| FR04 | Negative free cash flow | Free cash flow below zero |
| FR05 | High capital intensity | Capital expenditure intensity above 20% |
| FR06 | Weak cash conversion | Cash conversion ratio below 0.8 |
| FR07 | Exceptional growth | Revenue growth above 100% |
| FR08 | Net loss | Net income below zero |

FR07 is an informational indicator and is excluded from the adverse risk flag count.

## Scoring Methodology

Each triggered adverse risk rule contributes one point. All seven adverse rules have equal weight.

The classification hierarchy is:

- **HIGH:** Three or more adverse risk flags.
- **MODERATE:** One or two adverse risk flags.
- **INSUFFICIENT DATA:** Zero adverse flags with fewer than seven evaluated rules.
- **LOW:** Zero adverse flags with all seven rules evaluated.

## Historical Comparisons

Operating margin deterioration uses the preceding company-specific observation. A comparison is evaluated only when the previous fiscal year is consecutive and the previous operating margin is available.

Operating margin changes are expressed in percentage points.

## Assessment Coverage

The implementation counts non-null adverse risk flags using PostgreSQL's NUM_NONNULLS function.

An assessment is marked COMPLETE when all seven adverse flags are non-null and PARTIAL otherwise.

Partial coverage does not prevent Moderate or High classifications when adverse flags have been identified.

## Power BI Implementation

The Financial Risk Monitoring report provides:

- Total adverse risk flags.
- High-risk and moderate-risk record counts.
- Assessment coverage.
- Company-level benchmarking.
- Risk classification distribution.
- Revenue growth, margin change and cash flow indicators.

Company and fiscal-year filters support comparative analysis.

## Limitations

- Financial thresholds are project-defined heuristics and have not been calibrated against observed defaults, distress events or industry-specific risk distributions.
- Capital intensity varies across industries and company business models.
- Equal-weight scoring does not represent the severity or probability of individual risks.
- Fiscal years with unavailable historical observations have limited year-over-year assessment coverage.
- Some SQL rules currently classify missing inputs as non-triggered flags rather than unevaluated observations. Coverage should therefore be interpreted with this limitation.
- Exceptional growth is informational and is not inherently a negative financial outcome.
- The framework is not a predictive ML model, credit rating or investment recommendation.

## Implementation Reference

`backend/sql/views/04_financial_risk_monitoring.sql`

## Current Dataset Quality Verification

A read-only missing-value assessment was performed across
25 company-year observations.

| Financial field | Missing records |
|---|---:|
| Free cash flow | 0 |
| Capital expenditure intensity | 0 |
| Net income | 0 |
| Operating margin | 0 |

The identified missing-input handling limitation does not
affect these four fields in the current evaluated corpus.

Future datasets containing missing financial values require
additional null-handling safeguards before assessment
coverage can be interpreted reliably.