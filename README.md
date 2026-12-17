# Financial Intelligence & Document Copilot

An end-to-end financial intelligence platform combining SEC filing ingestion, financial data engineering, Power BI analytics, and evidence-grounded retrieval-augmented generation (RAG).

The platform enables users to explore company financial performance, compare business metrics, monitor rule-based financial risks, and ask natural-language research questions supported by SEC filing evidence.

## Business Objective

Financial analysts often work across structured financial statements and lengthy regulatory filings. This project combines quantitative financial analytics and qualitative document research in a unified portfolio project.

The system supports:

- Financial performance and profitability analysis
- Cross-company competitive benchmarking
- Cash flow and capital expenditure analysis
- Rule-based financial risk monitoring
- Natural-language financial research
- Evidence-grounded answers with source citations

## System Architecture

```mermaid
flowchart TD
    A[SEC EDGAR 10-K Filings] --> B[Financial Data Extraction]
    A --> C[Narrative Extraction and Chunking]
    B --> D[Data Validation and Transformation]
    D --> E[PostgreSQL Financial Warehouse]
    E --> F[Power BI Analytics]
    C --> G[Local Embedding Pipeline]
    G --> H[PostgreSQL and pgvector]
    I[React Research Interface] --> J[FastAPI]
    J --> K[Hybrid Retrieval]
    H --> K
    K --> L[Reciprocal Rank Fusion]
    L --> M[Evidence Context]
    M --> N[Ollama Qwen 2.5 7B]
    N --> O[Citation and Numerical Validation]
    O --> P[Approved Answer or Abstention]
    P --> I
```

## Dataset

The development corpus includes financial filings from five companies:

| Company | Ticker |
|---|---|
| Apple | AAPL |
| Microsoft | MSFT |
| NVIDIA | NVDA |
| Amazon | AMZN |
| Alphabet | GOOGL |

The evaluated dataset covers fiscal years 2021–2025, comprising 25 annual SEC 10-K filings.

Downloaded filing payloads are excluded from Git. The repository includes the downloader and evaluation datasets.

## Technology Stack

| Layer | Technology |
|---|---|
| Financial data processing | Python, pandas, BeautifulSoup, lxml |
| Database | PostgreSQL |
| Data modeling and migrations | SQLAlchemy, Alembic |
| Vector storage | pgvector |
| Embeddings | Sentence Transformers |
| Retrieval | Semantic search, PostgreSQL full-text search and Reciprocal Rank Fusion |
| LLM | Ollama, Qwen 2.5 7B |
| API | FastAPI, Pydantic, Uvicorn |
| Frontend | React, TypeScript, Vite |
| Business intelligence | Power BI, DAX |
| Testing | pytest, HTTPX, ESLint |
| Dependency management | uv, npm |

## Financial Analytics

The Power BI report includes four analytical pages:

1. **Executive Overview** — financial performance KPIs and comparative revenue analysis.
2. **Growth & Profitability** — revenue growth, CAGR, operating margin and net profit margin.
3. **Cash Flow & Benchmarking** — operating cash flow, capital expenditure, free cash flow and cash conversion.
4. **Financial Risk Monitoring** — rule-based financial risk classification and assessment coverage.

The semantic model uses a central financial performance fact table with company and fiscal-year dimensions.
[Financial Risk Monitoring Methodology](docs/financial_risk_methodology.md)

## Financial Document Copilot

The research interface allows users to filter financial filings by company, fiscal year and indexed filing section.

The RAG pipeline uses:

- Metadata-filtered semantic retrieval
- Optimized PostgreSQL keyword retrieval
- Reciprocal Rank Fusion
- Bounded evidence context construction
- Evidence-grounded answer generation
- Citation normalization and validation
- Numerical grounding checks
- Bounded corrective generation attempts
- Abstention when sufficient evidence is unavailable

## Evaluation and Testing

### Retrieval Evaluation

Semantic, keyword and hybrid retrieval were evaluated
across 25 financial research questions.

| Method | Precision@5 | Recall@5 | MRR@5 | NDCG@5 |
|---|---:|---:|---:|---:|
| Keyword | 82.40% | 56.12% | 0.873 | 0.674 |
| Semantic | 87.20% | 59.48% | 0.953 | 0.789 |
| Hybrid | 86.40% | 59.05% | 0.980 | 0.808 |

Hybrid retrieval achieved the strongest ranking performance,
while semantic retrieval achieved slightly higher precision
and recall.

These results represent the recorded retrieval benchmark
snapshot prior to final answer-level optimization.

The financial answer benchmark contains 25 answerable questions and five negative test cases.

| Metric | Baseline | Optimized |
|---|---:|---:|
| Positive-question pass rate | 96% | 100% |
| Negative abstention accuracy | 100% | 100% |
| Citation validity | 100% | 100% |
| Numerical grounding | 100% | 100% |
| Execution errors | 0 | 0 |
| Median positive latency | 13.70s | 13.72s |
| P95 positive latency | 18.98s | 20.45s |

The optimized benchmark achieved all 30 expected outcomes. Numerical grounding covers 19 evaluated checks, and citation validity covers 25 approved answers.

The codebase also passed 187 automated backend tests. TypeScript production compilation and ESLint completed successfully.

Benchmark evidence:

- [Baseline answer metrics](docs/evaluation/baseline_answer_metrics.json)
- [Optimized answer metrics](docs/evaluation/optimized_answer_metrics.json)
- [Retrieval summary](data/evaluation/retrieval_summary.csv)
- [Retrieval category summary](data/evaluation/retrieval_category_summary.csv)

## Repository Structure

```text
document-copilot/
├── backend/
│   ├── api/
│   ├── database/
│   ├── extraction/
│   ├── loading/
│   ├── migrations/
│   ├── rag/
│   ├── scripts/
│   ├── sql/
│   ├── tests/
│   └── validation/
├── data/
│   └── evaluation/
├── docs/
│   └── evaluation/
├── frontend/
├── powerbi/
│   └── financial_analytics.pbix
└── README.md
```

## Local Application Setup

Prerequisites:

- Python 3.12 or later
- uv
- A compatible Node.js installation with npm
- PostgreSQL with pgvector
- Ollama with Qwen 2.5 7B
- Power BI Desktop for report exploration

The application assumes that the required financial warehouse and RAG corpus have been populated.

### Backend

From the project root:

```powershell
cd backend
uv sync
uv run uvicorn api.main:app --host 127.0.0.1 --port 8000
```

API documentation: http://127.0.0.1:8000/docs

Health check: http://127.0.0.1:8000/health

### Frontend

In a separate terminal, from the project root:

```powershell
cd frontend
npm ci
npm run dev
```

Open http://127.0.0.1:5173.

The Vite development proxy forwards frontend requests to the local FastAPI service.

### Power BI

Open:

```text
powerbi/financial_analytics.pbix
```

Configure the appropriate database connection before refreshing the report.

### Run Backend Tests

```powershell
cd backend
uv run pytest -q
```

### Validate the Frontend

```powershell
cd frontend
npm run build
npm run lint
```

### Reproduce the Financial Answer Benchmark

After configuring the database, populating the corpus and starting Ollama:

```powershell
cd backend
uv run python -m scripts.evaluate_financial_answers
```

### Detailed Setup Documentation

- [Backend and database setup](docs/guides/backend-setup.md)
- [Frontend setup](docs/guides/frontend-setup.md)
- [Embedding pipeline](docs/embedding_pipeline.md)
- [RAG warehouse architecture](docs/rag_warehouse.md)
- [Warehouse ERD](docs/warehouse_erd.md)
- [Data dictionary](docs/data_dictionary.md)
- [Data quality report](docs/data_quality_report.md)

The complete fresh-database reproduction sequence has not
yet been independently validated.

## Sample Research Question

What antitrust and regulatory risks does Alphabet disclose?

Select Alphabet, FY2025, and all indexed sections. The application retrieves relevant evidence, generates an answer, applies quality validation and displays supporting SEC filing passages.

## Limitations

- The evaluation benchmark is small and was used during optimization.
- Independent benchmark performance has not yet been established.
- Citation validity does not guarantee claim-level citation faithfulness.
- Numerical validation covers the checks implemented in the evaluation pipeline.
- Local LLM generation introduces response latency.
- Company fiscal years have differing period-ending dates.
- Financial risk classifications are rule-based indicators, not investment recommendations.
- The new API is configured for local development and does not currently implement authentication.
- Production deployment, authorization and operational monitoring remain outside the implemented MVP.

## Attribution

## Attribution

This project extends the original
[Document Copilot](https://github.com/daveebbelaar/document-copilot)
starter repository by Dave Ebbelaar.

The extended implementation adds:

- Financial data engineering and warehouse modeling
- Financial KPI and rule-based risk monitoring
- Power BI analytical reporting
- Local BGE embeddings and Ollama-based generation
- Hybrid retrieval and financial answer evaluation
- Citation and numerical validation
- A dedicated financial research interface

Public redistribution of the derived source remains
pending clarification of the original repository's
license and publication permissions.

## Data Engineering and Warehouse Validation

The platform processes 25 SEC annual filings across five
companies and five fiscal years, producing:

- 100 extracted narrative documents
- 2,640 financial text chunks
- 2,640 locally generated embeddings
- 384-dimensional BGE embeddings

The warehouse implements transactional ingestion,
deterministic identifiers, artifact integrity validation,
source lineage, and restricted database reader/writer roles.

Database reconciliation completed 56,540 row-level
checks with zero recorded failures.

Controlled database benchmarks demonstrated approximately
30.15x faster indexed vector search and 17.52x faster
indexed keyword search compared with sequential execution.

These figures represent the specific database benchmark
workload, not overall application response times.

## RAG Configuration

| Parameter | Configuration |
|---|---|
| Embedding model | BAAI/bge-small-en-v1.5 |
| Embedding dimensions | 384 |
| Maximum chunk size | 384 tokens |
| Chunk overlap | 64 tokens |
| Embedding batch size | 8 |
| Vector retrieval candidates | 10 |
| Keyword retrieval candidates | 10 |
| Default hybrid top K | 5 |
| RRF constant | 60 |
| HNSW ef_search | 40 |
| Filtered semantic search | Exact cosine similarity |
| Generation model | Qwen 2.5 7B |