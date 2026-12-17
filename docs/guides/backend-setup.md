# Backend Setup — Financial Document Copilot

## 1. Prerequisites

- Python 3.12+
- uv
- PostgreSQL or Supabase PostgreSQL with pgvector support
- Ollama
- Access to the SEC EDGAR filing corpus

The backend uses locally generated BGE embeddings and the Qwen 2.5 7B model running through Ollama.

## 2. Install dependencies

From the repository root:

```powershell
cd backend
uv sync
```

The repository already contains `pyproject.toml` and `uv.lock`. Do not initialize another Python project or install the legacy starter-project dependencies.

## 3. Configure the environment

Use `backend/.env.example` as a reference to configure a local `.env` file.

Do not overwrite an existing working `.env` file or expose database credentials.

The financial warehouse and RAG pipeline require appropriate PostgreSQL connection settings, including:

```env
DATABASE_URL=<authorized-database-connection-url>
RAG_WRITER_DATABASE_URL=<restricted-writer-connection-url>
RAG_READER_DATABASE_URL=<restricted-reader-connection-url>
```

The example environment file also contains settings inherited from the original starter repository. Configure those only if required by the implemented code.

## 4. Create the structured financial warehouse

Schema migrations are maintained under:

```text
backend/migrations/versions/
```

For a new database, using an authorized migration connection, the intended command is:

```powershell
uv run alembic upgrade head
```

This assumes the repository's Alembic configuration and database privileges are correctly configured.

The migration history includes the financial warehouse, base financial view, KPI view, company rankings view and financial risk monitoring view.

## 5. Configure the RAG database

The RAG schema scripts are stored in:

```text
backend/sql/rag/
```

Apply the reviewed scripts in the following order using an authorized database administration connection:

1. `01_create_rag_schema.sql`
2. `02_rag_access_controls.sql`
3. `03_create_retrieval_indexes.sql`

The original development environment applied the RAG schema through the Supabase SQL Editor because administrator authentication through Python was unresolved.

Review role creation, password configuration, grants and script prerequisites before executing these scripts on a new database.

Use dedicated writer credentials for ingestion and read-only credentials for retrieval.

## 6. Populate the financial corpus

Download SEC annual filings using the existing downloader:

```powershell
uv run data/download.py
```

Run this command from the repository root.

The evaluated corpus contains 25 SEC 10-K filings covering five companies for fiscal years 2021–2025. Ensure the downloader selects this same period if reproducing the existing evaluation.

The repository contains the following pipeline scripts:

| Script | Purpose |
|---|---|
| batch_extract.py | Extract structured financial data |
| load_warehouse.py | Load financial analytics records |
| batch_narrative.py | Extract financial narratives |
| batch_chunk.py | Generate searchable text passages |
| batch_embeddings.py | Generate local embeddings |
| validate_embeddings.py | Validate embedding artifacts |
| load_rag_corpus.py | Load narrative documents and vectors |

The intended dependency sequence is financial extraction and warehouse loading, followed by narrative extraction, chunking, embedding generation, validation and RAG corpus ingestion.

A fresh-database replay of the entire sequence has not yet been independently verified. Review each script's input paths, arguments and prerequisites before executing it.

Do not rerun the full ingestion procedure against a working database solely to start the application.

## 7. Run Ollama

Ensure Ollama is installed and running.

Download the configured generation model if it is not already available:

```powershell
ollama pull qwen2.5:7b
```

The embedding configuration uses `BAAI/bge-small-en-v1.5` through Sentence Transformers.

Model configuration is maintained in:

```text
backend/rag/config.py
```

## 8. Start FastAPI

From the backend directory:

```powershell
uv run uvicorn api.main:app --host 127.0.0.1 --port 8000
```

The API is intended for local development.

- Health endpoint: http://127.0.0.1:8000/health
- Swagger documentation: http://127.0.0.1:8000/docs
- Financial endpoint: POST /api/v1/financial/ask

The health endpoint indicates application availability. It does not perform database or model readiness verification.

Public deployment requires additional authentication, authorization and security hardening.

## 9. Automated verification

Run:

```powershell
uv run pytest -q
```

The validated implementation passed 187 automated tests.

With the populated database and Ollama available, run:

```powershell
uv run python -m scripts.evaluate_financial_answers
```

The recorded optimized benchmark achieved all 30 expected question outcomes.

## 10. Known reproduction limitations

- Fresh-database setup has not been independently tested end to end.
- Administrator authentication through Python was unresolved at the RAG warehouse milestone.
- RAG schema initialization used manual SQL execution.
- Changed-corpus deletion and stale-chunk cleanup remain unimplemented.
- Downloaded filings and generated artifacts are not included in version control.