# Financial Analytics Warehouse — ER Diagram

```mermaid
erDiagram

    DIM_COMPANY ||--o{ DIM_FILING : publishes

    DIM_FILING ||--|| FACT_FINANCIAL_PERFORMANCE : contains

    DIM_FILING ||--o{ EXTRACTION_EVIDENCE : supports

    DIM_COMPANY {
        int company_id PK
        varchar ticker UK
        varchar company_name
        varchar cik UK
    }

    DIM_FILING {
        int filing_id PK
        int company_id FK
        smallint fiscal_year
        varchar form
        date period_start
        date report_date
        date filing_date
        varchar accession_number UK
        text primary_document
        text source_url
        text local_path
    }

    FACT_FINANCIAL_PERFORMANCE {
        int financial_id PK
        int filing_id FK
        numeric revenue
        numeric operating_income
        numeric net_income
        numeric operating_cash_flow
        numeric capital_expenditure
        varchar currency
        timestamptz extracted_at
    }

    EXTRACTION_EVIDENCE {
        int evidence_id PK
        int filing_id FK
        varchar metric
        text tag
        text context_id
        text unit_ref
        text raw_value
        int scale
        varchar sign
        text fact_id
        numeric source_value
    }
```
