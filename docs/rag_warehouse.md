# Financial RAG Warehouse

## 1. Overview

The Financial RAG Warehouse provides a persistent, searchable knowledge base for the AI-Powered Financial and Business Performance Analytics Platform.

It integrates SEC 10-K narrative disclosures with the existing relational financial analytics warehouse using PostgreSQL, pgvector and PostgreSQL full-text search.

## 2. Corpus Coverage

| Metric | Value |
|---|---:|
| Companies | 5 |
| Fiscal years | 2021–2025 |
| SEC filings | 25 |
| Extracted narrative documents | 100 |
| Searchable chunks | 2,640 |
| Stored embeddings | 2,640 |
| Embedding dimensions | 384 |

Supported companies: AAPL, MSFT, NVDA, AMZN and GOOGL.

Supported sections:

- Item 1 — Business
- Item 1A — Risk Factors
- Item 7 — Management's Discussion and Analysis
- Item 7A — Quantitative and Qualitative Disclosures About Market Risk

## 3. Database Architecture

The `rag` schema contains two primary tables:

- `rag.documents`: Extracted narrative sections linked to the corresponding SEC filing.
- `rag.chunks`: Token-bounded text passages, vector embeddings, source offsets, content hashes and generated full-text search vectors.

Relational lineage:

`analytics.dim_company → analytics.dim_filing → rag.documents → rag.chunks`

This structure supports company, fiscal year and section-level filtering while preserving SEC source attribution.

## 4. Embedding Configuration

| Parameter | Value |
|---|---|
| Model | BAAI/bge-small-en-v1.5 |
| Dimensions | 384 |
| Data type | Float32 |
| Normalization | L2 |
| Maximum chunk size | 384 tokens |
| Chunk overlap | 64 tokens |
| Embedding version | 1.0.0 |
| Chunking version | 1.0.0 |

Embeddings are generated locally using Sentence Transformers.

## 5. Transactional Ingestion

The ingestion pipeline validates local artifact hashes, embedding dimensions, normalization, metadata consistency and source lineage before database loading.

Documents and chunks are persisted through transactional upserts.

Reliability tests verified:

- Logical ingestion idempotency.
- Transaction rollback following a constraint violation.
- Reader write restrictions.
- Referential integrity.
- Complete corpus coverage.

## 6. Database Security

Two restricted application roles are implemented:

- `rag_writer`: Authorized document and chunk ingestion.
- `rag_reader`: Read-only retrieval access.

Row-level security, explicit grants and restricted schema access are enabled. Database credentials are stored in local environment variables and excluded from version control.

## 7. Retrieval Indexes

| Index | Type | Size |
|---|---|---:|
| idx_chunks_embedding_hnsw | HNSW | 5,216 kB |
| idx_chunks_search_vector_gin | GIN | 1,256 kB |
| idx_documents_section | B-tree | 16 kB |

Primary-key and unique-constraint indexes provide additional relational integrity and lookup support.

All seven database indexes were verified as valid and ready.

## 8. Controlled Performance Benchmark

Benchmarks used two warm-up runs and seven measured executions per configuration, alternating indexed and sequential execution using restricted reader credentials.

| Metric | Sequential | Indexed | Speedup |
|---|---:|---:|---:|
| Vector search | 10.884 ms | 0.361 ms | 30.15x |
| Keyword search | 10.810 ms | 0.617 ms | 17.52x |

Median database execution latency decreased by 96.68% for vector retrieval and 94.29% for keyword retrieval.

Median shared-buffer hits decreased from 8,783 to 334 for vector retrieval and from 8,913 to 238 for keyword retrieval.

These measurements represent database execution time for specific benchmark queries, not end-to-end application response latency.

## 9. Database Reconciliation

Full database-to-artifact reconciliation produced:

| Metric | Result |
|---|---:|
| Documents reconciled | 100 |
| Chunks reconciled | 2,640 |
| Embeddings reconciled | 2,640 |
| Document checks | 1,100 |
| Chunk checks | 55,440 |
| Total row-level checks | 56,540 |
| Failed checks | 0 |
| Maximum embedding discrepancy | 0.0 |

Every stored embedding matched its corresponding local float32 vector exactly.

## 10. HNSW Recall Evaluation

Twenty financial questions were evaluated against exact cosine similarity search.

| ef_search | Mean Recall@5 | Mean Recall@10 | Median execution |
|---:|---:|---:|---:|
| 40 | 100% | 100% | 0.449 ms |
| 80 | 100% | 99% | 0.704 ms |
| 120 | 100% | 99% | 0.912 ms |

Selected configuration:

- Distance metric: Cosine
- m: 16
- ef_construction: 64
- ef_search: 40

Recall measures nearest-neighbor agreement with exact retrieval, not semantic relevance or generated answer accuracy.

The small reduction in observed Recall@10 at higher search breadth remains unexplained. Equal-distance embeddings are a possible contributing factor.

## 11. Metadata-Filtered Retrieval

Ten validation cases tested company, fiscal year and section filters, including unsupported requests.

Results:

- Passed: 10/10
- Metadata leakage: 0
- Correctly handled empty-result cases: 2
- Correct handling of candidate pools smaller than the requested retrieval depth.

Exact filtered retrieval uses a materialized candidate set before cosine similarity ranking to avoid approximate candidate loss.

## 12. Selected Retrieval Strategy

| Scenario | Strategy |
|---|---|
| Unfiltered semantic retrieval | HNSW |
| Metadata-filtered semantic retrieval | Exact cosine similarity |
| Keyword retrieval | GIN full-text search |
| Hybrid retrieval | Implemented Reciprocal Rank Fusion |

## 13. Reproducibility

Execute the following commands from the backend directory:

```bash
uv run python -m scripts.test_rag_database
uv run python -m scripts.test_ingestion_reliability
uv run python -m scripts.benchmark_retrieval_indexes
uv run python -m scripts.validate_rag_warehouse
uv run python -m scripts.evaluate_hnsw_recall
uv run python -m scripts.validate_filtered_retrieval
```

## 14. Known Limitations

- The corpus contains five companies and five fiscal years.
- Performance benchmarks cover a limited query workload.
- HNSW recall results do not establish semantic relevance.
- Metadata filtering tests use explicitly supplied filters rather than automatic question interpretation.
- Filtered keyword retrieval and hybrid retrieval remain pending.
- Administrator Python authentication remains unresolved; RAG schema migrations were applied manually through the Supabase SQL Editor.
- Changed-corpus deletion and stale-chunk cleanup are not implemented.
- End-to-end generation latency, citation correctness and financial answer accuracy remain to be evaluated.

## 15. Implementation Status

PostgreSQL pgvector integration, transactional ingestion, access controls, indexing, database reconciliation and initial vector retrieval validation are complete.

The retrieval layer implements metadata-filtered semantic search,
PostgreSQL full-text keyword search, and Reciprocal Rank Fusion.

The retrieved evidence supports local LLM generation through Ollama,
with citation validation, numerical grounding checks, corrective
generation attempts, and evidence-based abstention.

The financial research pipeline is exposed through FastAPI and
integrated with a React and TypeScript research interface.

