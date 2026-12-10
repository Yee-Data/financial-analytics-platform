Financial Data Dictionary
Project: AI-Powered Financial and Business Performance Analytics Platform
Version: 1.0
Status: Extraction and validation implemented; warehouse schema proposed
1. Purpose and Scope
This document defines the financial datasets, field semantics, data types, relationships, transformation policies and quality controls used by the platform. It supports consistent financial analysis, reproducibility and metric-level auditability.
Attribute	Definition
Source	SEC EDGAR annual 10-K filings
Companies	Apple (AAPL), Microsoft (MSFT), NVIDIA (NVDA), Amazon (AMZN), Alphabet (GOOGL)
Fiscal years	2021–2025, company-specific fiscal calendars
Source filings	25
Financial record grain	One consolidated annual record per company and fiscal year
Core metrics	Revenue, operating income, net income, operating cash flow, capital expenditure
Expected financial records	25
Expected metric evidence records	125
Currency	USD, actual monetary units


2. Data Layers
Layer	Location	Status	Purpose
Raw	data/downloads/	Implemented	Original HTML filings and manifest
Staging	data/staging/	Implemented	Standardized financial records, evidence and validation reports
Reference	data/reference/	Implemented	Manually collected FY2025 financial values
Warehouse	PostgreSQL	Proposed	Relational storage and analytical queries
Consumption	Power BI and AI Copilot	Planned	Business analytics and grounded financial answers


3. Raw Filing Manifest
File: data/downloads/manifest.json

The manifest contains source, generated_at_utc, form, downloaded_count and a filings array. Each filing entry contains:
Field	Logical type	Description
ticker	String	Company trading symbol
cik	String	SEC Central Index Key; preserve leading zeros
form	String	Filing type, 10-K in current scope
filing_date	Date	Date submitted to the SEC
report_date	Date	End date of the reported fiscal period
accession_number	String	Unique SEC filing identifier
primary_document	String	Original primary filing document name
source_url	String	Original SEC filing URL
local_path	String	Path relative to data/downloads/


The accession number is the natural filing key. Original HTML files must remain unchanged.
4. Staging Financial Dataset
File: data/staging/financial_performance.csv
Grain: One row per company and fiscal year.
Natural key: (ticker, fiscal_year); accession_number is also unique within the current scope.

CSV files do not enforce types; the following are logical types and intended warehouse mappings.
Field	Logical type	Description
ticker	String	Company trading symbol
company_name	String	Registrant name from filing metadata
cik	String	SEC company identifier
fiscal_year	Integer	Fiscal year from dei:DocumentFiscalYearFocus
period_start	Date	Start of consolidated annual reporting period
period_end	Date	End of annual reporting period; matches manifest report_date
filing_date	Date	SEC submission date
accession_number	String	Filing identifier
currency	String (3)	USD
revenue	Decimal	Consolidated annual revenue
operating_income	Decimal	Consolidated operating profit or loss
net_income	Decimal	Consolidated net income or loss
operating_cash_flow	Decimal	Net cash provided by or used in operating activities
capital_expenditure	Decimal	Positive gross cash expenditure on productive assets
source_url	String	Original filing URL
extracted_at	UTC timestamp	Extraction run timestamp


Missing metrics are represented as null, not zero. The current complete dataset is expected to contain all five metrics per record. Negative operating income, net income and operating cash flow are permitted.
5. Core Financial Metrics and XBRL Mapping
Tags are evaluated in the listed priority order for each metric. Extraction accepts matching company, annual period, consolidated context and USD monetary unit. Identical duplicate facts are accepted once; conflicting values for a selected tag raise an error.
Metric	Approved XBRL tags (priority order)	Interpretation
revenue	us-gaap:RevenueFromContractWithCustomerExcludingAssessedTax; us-gaap:Revenues; us-gaap:SalesRevenueNet	Consolidated annual sales or revenue
operating_income	us-gaap:OperatingIncomeLoss	Operating profit or loss
net_income	us-gaap:NetIncomeLoss	Net income or loss as tagged in the filing
operating_cash_flow	us-gaap:NetCashProvidedByUsedInOperatingActivities	Operating cash generation or consumption
capital_expenditure	us-gaap:PaymentsToAcquirePropertyPlantAndEquipment; us-gaap:PaymentsToAcquireProductiveAssets; nvda:PurchasesOfPropertyAndEquipmentAndIntangibleAssets	Gross cash expenditure on productive assets


The mapping reflects the current extraction implementation and selected companies, not a universal XBRL taxonomy mapping.
6. Extraction Evidence Dataset
File: data/staging/extraction_evidence.csv
Grain: One selected source fact per filing and metric.
Natural key: (accession_number, metric).
Field	Logical type	Description
ticker	String	Company symbol
fiscal_year	Integer	Fiscal year
accession_number	String	Associated SEC filing
metric	String	Standardized metric name from Section 5
value	Decimal	Normalized source value before analytical CapEx sign standardization
tag	String	Selected XBRL concept name
context_id	String	XBRL reporting context identifier
unit_ref	String	XBRL unit identifier, resolved to USD during extraction
raw_value	String	Original displayed numeric text
scale	Integer	Base-10 scaling exponent
sign	String / null	XBRL sign attribute, typically - or absent
fact_id	String / null	Original XBRL fact identifier, when supplied
source_url	String	SEC filing URL
local_path	String	Relative path to original HTML


Normalization: remove numeric grouping commas, parse with Decimal, multiply by 10 raised to scale, and apply the XBRL sign attribute. CapEx is subsequently converted to its absolute value in the analytical dataset; the evidence value retains the source sign.

Example: raw value 133,050, scale 6, no negative sign produces 133050000000 USD.
7. Reference and Validation Datasets
7.1 Financial Reference
File: data/reference/financial_reference.csv
Field	Logical type	Description
ticker	String	Company symbol
fiscal_year	Integer	Fiscal year, currently 2025
metric	String	Standardized financial metric
expected_value	Decimal	Manually collected and standardized reference amount
currency	String	USD
source_section	String	Filing section used for reference


The reference dataset covers 25 of 125 metrics (20%). The key is (ticker, fiscal_year, metric).
7.2 Extraction Errors
File: data/staging/extraction_errors.csv
Field	Description
ticker	Company symbol
report_date	Fiscal period end
accession_number	Filing identifier
error_type	Python exception class
error_message	Diagnostic error text


This report captures filing-level extraction exceptions. Missing individual metrics are checked separately by structural validation.
7.3 Validation Reports
File	Grain	Fields / contents
structural_validation_report.csv	One row per structural rule	Rule and pass result
financial_reconciliation_report.csv	One row per reference metric	ticker, fiscal_year, metric, expected_value, actual_value, difference, currency, source_section, status, reason
financial_quality_report.csv	One row per applicable financial rule and company-year	ticker, fiscal_year, rule_id, rule_name, severity, observed_value, status
lineage_validation_report.csv	One row per evidence record and lineage rule	ticker, fiscal_year, accession_number, metric, rule_id, rule_name, status


Financial quality status values are PASS, WARNING and FAIL. A warning indicates an observation requiring review, not necessarily incorrect data.
8. Proposed PostgreSQL Warehouse Schema
The following schema is a design specification for Phase 5, not an existing database. PK = primary key; FK = foreign key; UQ = unique; NN = not null. Identity keys are generated by PostgreSQL.
8.1 dim_company
Grain: One row per company. Expected rows: 5.
Column	PostgreSQL type	Constraints	Description
company_id	INTEGER	PK, identity	Surrogate company key
ticker	VARCHAR(10)	NN, UQ	Trading symbol
company_name	VARCHAR(100)	NN	Registrant name
cik	VARCHAR(10)	NN, UQ	SEC identifier with leading zeros


8.2 dim_filing
Grain: One row per annual filing. Expected rows: 25.
Column	PostgreSQL type	Constraints	Description
filing_id	INTEGER	PK, identity	Surrogate filing key
company_id	INTEGER	NN, FK	References dim_company
fiscal_year	SMALLINT	NN	Company fiscal year
form	VARCHAR(10)	NN	SEC form type
period_start	DATE	NN	Fiscal period start
report_date	DATE	NN	Fiscal period end
filing_date	DATE	NN	SEC submission date
accession_number	VARCHAR(25)	NN, UQ	SEC filing identifier
primary_document	TEXT	NN	Original document name
source_url	TEXT	NN	SEC filing URL
local_path	TEXT	NN	Relative raw file path


Additional constraint: UNIQUE (company_id, fiscal_year) for the current 10-K-only, no-amendments scope. Filing date must be later than report date; period start must not follow report date.
8.3 fact_financial_performance
Grain: One consolidated financial record per filing. Expected rows: 25.
Column	PostgreSQL type	Constraints	Description
financial_id	INTEGER	PK, identity	Surrogate financial key
filing_id	INTEGER	NN, FK, UQ	References dim_filing
revenue	NUMERIC(20,2)	Nullable	Annual consolidated revenue
operating_income	NUMERIC(20,2)	Nullable	Operating profit or loss
net_income	NUMERIC(20,2)	Nullable	Net profit or loss
operating_cash_flow	NUMERIC(20,2)	Nullable	Operating cash flow
capital_expenditure	NUMERIC(20,2)	Nullable	Positive gross cash CapEx
currency	CHAR(3)	NN	USD
extracted_at	TIMESTAMPTZ	NN	Extraction timestamp


Monetary columns remain nullable to preserve missing-value semantics, but the current warehouse load must reject incomplete financial records through the quality gate. Proposed checks: positive revenue when present, nonnegative CapEx when present, and currency = USD.
8.4 extraction_evidence
Grain: One selected fact per filing and metric. Expected rows: 125.
Column	PostgreSQL type	Constraints	Description
evidence_id	INTEGER	PK, identity	Surrogate evidence key
filing_id	INTEGER	NN, FK	References dim_filing
metric	VARCHAR(40)	NN	Standardized metric name
tag	TEXT	NN	Selected XBRL concept
context_id	TEXT	NN	Reporting context identifier
unit_ref	TEXT	NN	Original unit identifier
raw_value	TEXT	NN	Original numeric text
scale	INTEGER	NN	XBRL scaling exponent
sign	VARCHAR(1)	Nullable	Original sign attribute
fact_id	TEXT	Nullable	Original XBRL fact identifier
source_value	NUMERIC(20,2)	NN	Normalized source value


Additional constraint: UNIQUE (filing_id, metric). Metric names are restricted to the five approved metrics. Source URL, company, fiscal year and local path are obtained through the filing and company relationships rather than duplicated here. The staging value field maps to warehouse source_value.
8.5 Relationships
```mermaid
erDiagram
    dim_company ||--o{ dim_filing : has
    dim_filing ||--o| fact_financial_performance : describes
    dim_filing ||--o{ extraction_evidence : supports
```
Each successfully loaded filing is expected to have one financial record and five evidence records. Foreign keys alone do not enforce these minimum child counts; loading validation must enforce them.
9. Derived Financial KPIs
Derived KPIs are calculated using SQL, Python or DAX, not generated by an LLM or stored redundantly in the core fact table.
KPI	Formula	Unit
Revenue growth YoY	(Current revenue - prior revenue) / prior revenue × 100	%
Operating margin	Operating income / revenue × 100	%
Net margin	Net income / revenue × 100	%
Free cash flow (FCF)	Operating cash flow - capital expenditure	USD
Operating income growth signal	(Current operating income - prior operating income) / ABS(prior operating income) × 100	%


Return null for unavailable prior-year data or zero denominators. Compare consecutive fiscal years within the same company. The operating income growth signal uses an absolute prior-year denominator to preserve directional interpretation; flag loss-to-profit transitions when presenting it as business growth.
10. Financial Standardization Policies
- All monetary values are stored in actual USD units.
- Use decimal arithmetic for financial normalization and reconciliation.
- Capital expenditure represents positive gross cash expenditure on productive assets.
- Capital expenditure may include intangible assets.
- Proceeds from asset disposals are excluded from CapEx.
- Unpaid capital purchases and separately classified financing cash flows are excluded from the selected gross investing cash expenditure definition.
- Free cash flow = Operating Cash Flow - Capital Expenditure.
- Free cash flow may differ from company-reported measures.
- Fiscal years follow company-specific reporting calendars.
- Use current-year consolidated annual facts from the corresponding original filing.
- Exclude segment-level and other dimensional facts from consolidated metrics.
- Historical restatements are outside the current scope.
- Original XBRL values are preserved in extraction evidence.
- Missing values are null, never silently replaced with zero.
- Preserve CIKs and accession numbers as strings.
- Dates use ISO 8601 (YYYY-MM-DD); extraction timestamps use UTC.
11. Data Quality and Governance Controls
Control	Policy
Completeness	25 financial records and 125 metric evidence records expected
Uniqueness	No duplicate company-year, accession number or filing-metric evidence keys
Currency	Consolidated monetary facts must resolve to USD
Fiscal duration	350–380 inclusive days for the selected annual filings
Chronology	Filing date later than fiscal period end
Revenue	Positive for the selected companies
CapEx	Nonnegative after standardization
Reconciliation	Exact Decimal comparison against FY2025 reference values
Anomaly monitoring	Warn for margins outside ±100%, negative FCF, CapEx above operating cash flow, or absolute YoY growth above 100%
Lineage	Check evidence associations, approved tags, identifiers, file existence, reconstructed values and analytical value consistency
Quality gate	Hard failures must block warehouse loading once integration is implemented


The anomaly thresholds are project-specific, not universal accounting rules. Negative FCF and CapEx exceeding operating cash flow are equivalent conditions under the project definition and may generate overlapping warnings.
12. Limitations and Future Extensions
- Independent reference reconciliation covers FY2025 only; historical values and anomalies require further source verification.
- Evidence consistency checks do not independently reopen and verify every original XBRL fact.
- XBRL tag mappings and annual-period rules are scoped to the selected companies and filings.
- Gross CapEx and FCF definitions may differ from company-reported measures and across companies.
- Fiscal years are not necessarily aligned to calendar years across companies.
- Segment-level financial modeling, historical restatements and amended filings are deferred.
- PostgreSQL schema, load transactions and enforced database constraints are proposed for Phase 5.
- Power BI and AI Copilot consumption layers are not yet implemented.
13. Related Documentation
- PROJECT_CHARTER.md — scope and objectives
- docs/data_quality_report.md — validation results and limitations
- docs/architecture.md — architecture documentation
- data/README.md — source data documentation

## Warehouse Architecture Decisions

- Database: Supabase PostgreSQL 17.12.
- Warehouse schema: analytics.
- Database connectivity: SQLAlchemy and Psycopg 3.
- Schema management: Alembic migrations.
- Primary keys: database-generated integer identifiers.
- Financial precision: NUMERIC(20,2).
- Loading strategy: transactional, idempotent upserts.
- Derived financial KPIs: SQL views.
- Metric-level lineage: extraction_evidence table.
- Access permissions: explicitly managed.
- Document embeddings: deferred to the AI Copilot phase.