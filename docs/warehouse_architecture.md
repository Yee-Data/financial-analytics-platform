Financial Analytics Warehouse — Architecture and Design
1. Overview
The Financial Analytics Warehouse is a PostgreSQL-based analytical data platform designed to support financial performance analysis, competitive benchmarking, rule-based risk monitoring and AI-assisted financial research.

The warehouse transforms financial information extracted from SEC annual reports into structured, validated and traceable analytical datasets.
2. Dataset Scope
Attribute	                        Description
Data source	                        SEC EDGAR
Filing type	                        Form 10-K
Companies	                        Apple, Microsoft, NVIDIA, Amazon, Alphabet
Fiscal years	                    2021–2025
Annual filings	                    25
Financial metrics per filing	    5
Financial observations	            125
Currency	                        USD
Reporting frequency	                Annual


3. Technology Stack
Technology	                            Responsibility
Python	                                Financial extraction and transformation
BeautifulSoup and lxml	                Inline XBRL parsing
Pandas	                                Data validation and reconciliation
PostgreSQL	                            Relational data warehouse
Supabase	                            Managed PostgreSQL infrastructure
SQLAlchemy	                            Database modeling and operations
Psycopg 3	                            PostgreSQL connectivity
Alembic	                                Database schema version control
pytest	                                Automated testing
SQL	                                    Analytical transformations and financial KPIs
Power BI and DAX	                    Interactive financial analytics and benchmarking dashboards
AI Financial Copilot	                Evidence-grounded financial research interface using hybrid RAG
FastAPI	                                Financial research API
React and TypeScript	                Financial research web application


4. Warehouse Architecture
The warehouse uses a dedicated PostgreSQL schema named analytics.

The data pipeline follows this sequence:

SEC EDGAR filings → Inline XBRL extraction → CSV staging → Data quality validation → Transactional PostgreSQL loading → Analytical SQL views → Business intelligence and AI applications.

Raw financial filings are preserved separately from transformed analytical records.

A companion document research pipeline extracts narrative sections from the same SEC filings, chunks the text, generates local embeddings, and stores searchable passages in the PostgreSQL rag schema. Hybrid retrieval combines semantic and keyword search using Reciprocal Rank Fusion. FastAPI exposes evidence-grounded generation through Ollama to the React research interface.

Power BI uses the structured financial warehouse; the research interface uses retrieved filing passages. Derived financial KPIs are calculated in the analytical SQL layer and are not automatically available to the RAG answer generator.
5. Relational Data Model
dim_company
Stores company identifiers and descriptive attributes.
- Primary key: company_id
- Unique identifiers: ticker, cik
- Expected records: 5
dim_filing
Stores annual filing metadata, fiscal reporting periods and source references.
- Primary key: filing_id
- Foreign key: company_id
- Unique constraints: accession_number and company_id/fiscal_year
- Expected records: 25
fact_financial_performance
Stores consolidated annual financial metrics.
- Primary key: financial_id
- Foreign key: filing_id
- Grain: one financial record per annual filing
- Expected records: 25
Financial metrics:
- Revenue
- Operating income
- Net income
- Operating cash flow
- Capital expenditure
extraction_evidence
Stores metric-level extraction provenance.
- Primary key: evidence_id
- Foreign key: filing_id
- Unique constraint: filing_id/metric
- Expected records: 125
Evidence includes XBRL tags, context identifiers, unit references, original values, scaling factors, signs, fact identifiers and normalized source values.
6. Warehouse Population
Table	Expected records
dim_company	5
dim_filing	25
fact_financial_performance	25
extraction_evidence	125
Total	180


7. ETL Loading Strategy
The warehouse loading pipeline validates staging records before establishing a database write transaction.

Records are loaded in dependency order:
1. Company dimensions
2. Filing dimensions
3. Financial performance facts
4. Extraction evidence
PostgreSQL upserts support repeatable loading without duplicate business keys.

All warehouse writes occur within a single database transaction. Failed operations trigger transaction rollback.

Record counts are verified before committing the transaction.
8. Analytical SQL Layer
vw_financial_base
Combines company, filing and financial performance records into a unified analytical dataset.

Maintains one record per company-year and calculates standardized free cash flow.
vw_financial_kpis
Provides deterministic financial calculations using SQL expressions, common table expressions and window functions.
vw_company_rankings
Provides fiscal-year-specific competitive benchmarking using DENSE_RANK.

Eight ranking dimensions cover revenue, revenue growth, operating income, operating margin, net income, net profit margin, free cash flow and free cash flow margin.
vw_financial_risk_monitoring
Implements seven business warning indicators and one informational growth anomaly indicator.

Provides warning counts, monitoring categories and assessment coverage.
9. Financial KPI Definitions
KPI	                                    Calculation
Revenue growth	                        Annual revenue change / prior-year revenue × 100
Operating income growth	                Annual operating income change / prior-year operating income × 100
Net income growth	                    Annual net income change / prior-year net income × 100
Operating margin	                    Operating income / revenue × 100
Net profit margin	                    Net income / revenue × 100
Free cash flow	                        Operating cash flow − capital expenditure
FCF margin	                            Free cash flow / revenue × 100
Operating cash flow margin	            Operating cash flow / revenue × 100
CapEx intensity	                        Capital expenditure / revenue × 100
Cash conversion ratio	                Operating cash flow / net income


Growth calculations require consecutive fiscal years and positive historical denominators.

Unavailable or unsuitable denominators produce NULL values.

Cash conversion is calculated only when net income is positive.
10. Financial Monitoring Rules
Rule	Indicator	                        Threshold
FR01	Revenue contraction	                Growth below 0%
FR02	Operating income contraction	    Growth below 0%
FR03	Margin deterioration	            Decline of at least 5 percentage points
FR04	Negative free cash flow	            FCF below zero
FR05	High capital intensity	            CapEx intensity above 20%
FR06	Weak cash conversion	            Ratio below 0.8
FR07	Exceptional growth	                Revenue growth above 100%
FR08	Net loss	                        Net income below zero


Monitoring categories:
- HIGH: Three or more warning indicators.
- MODERATE: One or two warning indicators.
- LOW: No warnings and complete assessment coverage.
- INSUFFICIENT DATA: No observed warnings but incomplete assessment coverage.
Exceptional revenue growth is informational and excluded from the warning count.

These thresholds are project-defined analytical heuristics, not validated credit ratings.
11. Data Quality and Governance
The platform implements multiple validation layers:
- Structural data validation
- Financial source reconciliation
- Financial anomaly detection
- Metric-level data lineage validation
- Automated Python testing
- Warehouse reconciliation
- Analytical view validation
- Database access permission checks
Validation reports are generated as CSV artifacts for reproducibility and auditing.
12. Validation Targets
Validation layer	                Expected checks
Structural validation	                14
Manual source reconciliation	        25
Financial quality validation	        240
Automated Python tests	                55
Data lineage validation	                1,250
Warehouse reconciliation	            1,229
Analytical view validation	            29


The validation targets above relate to the financial warehouse
development phase. The subsequent end-to-end platform development
expanded the automated backend test suite to 192 passing tests.

The final financial RAG benchmark recorded 25 approved answers,
five correct abstentions, zero execution errors and 20 successful
numerical grounding checks.

The financial quality validation previously identified 10 warning instances and zero hard failures.

Actual execution results should be verified against the generated validation reports and test logs.

Manual source reconciliation covers 25 of the 125 financial observations.
13. Security and Access Control
- Database credentials are managed through environment variables.
- Database connection configuration uses SSL settings.
- Financial tables and views are organized in the dedicated analytics schema.
- Analytical validation uses read-only database transactions.
- Dedicated RAG reader and writer roles are implemented.
- The RAG reader has SELECT-only privileges on rag.documents and rag.chunks.
- The RAG writer has SELECT, INSERT and UPDATE privileges on those two tables.
- Neither role has DELETE or TRUNCATE privileges on those tables.
- Both roles were verified to have no superuser, database creation, role creation, replication or RLS bypass privileges.
- Row-level security policies are defined for the shared RAG corpus. They do not implement per-user document isolation.
- Production application authentication, dedicated BI access roles and a comprehensive database security audit remain future enhancements.
The database privilege inspection confirms the current permissions of the two RAG roles on the two RAG tables; it does not establish effective permissions for every role and object in the database.
14. Engineering Decisions
- Financial values are stored in actual USD units using PostgreSQL NUMERIC precision.
- Fiscal years are maintained independently of filing dates.
- Capital expenditure is standardized as positive spending.
- Original extraction values and signs are preserved in evidence records.
- Missing financial information is not replaced with zero.
- Derived KPIs are calculated in SQL rather than generated by an LLM.
- Analytical views preserve the company-year grain to prevent aggregation errors.
- Alembic migrations provide version-controlled schema deployment.
- Versioned SQL files referenced by migrations must remain immutable.
15. Known Limitations
- The dataset contains five companies and five fiscal years.
- Financial reporting periods differ across companies.
- Historical restatements are not automatically incorporated.
- Manual source reconciliation covers only 20% of extracted financial observations.
- Standardized free cash flow may differ from company-reported non-GAAP definitions.
- Financial monitoring thresholds are not industry-adjusted.
- Rankings apply only to the selected company universe.
- Analytical validation covers selected calculations rather than every possible financial condition.
- Segment-level financial analysis is not yet implemented.
- The current warehouse is a portfolio-scale batch analytics system, not a production enterprise deployment.
- The answer benchmark is small and was used during optimization; gate pass rates do not establish universal factual accuracy.
- Citation validity checks do not establish claim-level faithfulness. Numerical grounding checks cover supported percentage literals rather than all financial calculations.
- Fresh installation and end-to-end reproduction on an independent environment have not been verified.
16. Downstream Applications
The platform supports the following downstream applications:
- Executive financial performance dashboards
- Revenue and profitability trend analysis
- Competitive financial benchmarking
- Cash flow and capital expenditure analysis
- Financial warning monitoring
- Source-grounded AI financial research through the companion narrative RAG pipeline
17. Conclusion
The warehouse establishes a structured and traceable foundation for financial business intelligence by combining relational data modeling, automated ETL, financial reconciliation, deterministic SQL analytics and documented governance controls.