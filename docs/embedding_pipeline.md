# Financial Narrative Embedding Pipeline

## 1. Objective

Transform financial narrative disclosures from SEC annual filings into searchable numerical representations for a retrieval-augmented financial analytics assistant.

The embedding pipeline complements the structured PostgreSQL financial warehouse and Power BI analytical dashboards.

## 2. Dataset Scope

| Parameter | Value |
|---|---|
| Data source | SEC EDGAR |
| Filing type | 10-K |
| Companies | AAPL, MSFT, NVDA, AMZN, GOOGL |
| Fiscal years | 2021–2025 |
| Annual filings | 25 |
| Narrative documents | 100 |
| Financial chunks | 2,640 |

Extracted sections:

- Item 1 — Business
- Item 1A — Risk Factors
- Item 7 — Management's Discussion and Analysis
- Item 7A — Market Risk

## 3. Embedding Configuration

| Parameter | Configuration |
|---|---|
| Model | BAAI/bge-small-en-v1.5 |
| Dimensions | 384 |
| Maximum model sequence length | 512 tokens |
| Maximum chunk size | 384 tokens |
| Target chunk overlap | 64 tokens |
| Inference device | CPU |
| Batch size | 8 |
| Precision | Float32 |
| Normalization | L2 |
| Similarity metric | Cosine similarity |
| Embedding version | 1.0.0 |
| Paid inference API cost | $0 |

## 4. Performance Benchmark

A reproducible sample of 128 financial chunks was used to compare batch sizes.

| Batch size | Encoding time (seconds) | Chunks/second |
|---|---:|---:|
| 8 | 11.97 | 10.69 |
| 16 | 12.26 | 10.44 |
| 32 | 12.52 | 10.23 |
| 64 | 13.41 | 9.55 |

Batch size 8 was selected based on the highest observed throughput.

## 5. Full Corpus Execution

| Metric | Observed result |
|---|---:|
| Generated vectors | 2,640 |
| Matrix shape | 2,640 × 384 |
| Numerical values | 1,013,760 |
| Encoding time | 4.45 minutes |
| Throughput | 9.89 chunks/second |
| Vector file size | 3.87 MiB |

## 6. Data Quality and Governance

The embedding pipeline implements:

- SHA-256 artifact integrity checks.
- Deterministic chunk identifiers.
- Source document lineage.
- Vector-to-chunk metadata alignment.
- Token-limit validation.
- Numerical precision and dimension checks.
- Finite-value validation.
- L2 normalization checks.
- Sample embedding reproducibility.
- Duplicate embedding investigation.

### Validation Results

| Metric | Result |
|---|---:|
| Total checks | 5,313 |
| Passed | 5,312 |
| Warnings | 1 |
| Failed | 0 |
| Metadata alignment | 2,640/2,640 |
| Content integrity | 2,640/2,640 |
| Sample reproducibility | 20/20 |

### Exception Register

Exception ID: EV15

Five duplicate embedding groups contained distinct source content hashes.

Diagnostic investigation established that all five groups produced identical token sequences. No unexplained duplicate groups remained.

Disposition: Accepted explained exception.

All embeddings and source metadata were retained to preserve filing-level traceability.

The original validation warning remains recorded for audit purposes.

## 7. Generated Artifacts

| Artifact | Purpose |
|---|---|
| financial_chunks.jsonl | Source financial passages |
| embeddings.npy | Float32 embedding matrix |
| embedding_index.jsonl | Vector-to-chunk mapping |
| embedding_manifest.json | Model configuration and artifact checksums |
| embedding_validation_report.csv | Quality validation results |
| duplicate_embedding_report.json | Duplicate vector investigation |

## 8. Execution Commands

Run from the backend directory:

```powershell
uv run python -m scripts.benchmark_embeddings
uv run python -m scripts.batch_embeddings
uv run python -m scripts.validate_embeddings
uv run python -m scripts.inspect_duplicate_embeddings
```

## 9. Preliminary Retrieval Evaluation

A Microsoft FY2025 cybersecurity query was evaluated against 50 risk-factor chunks.

The three highest cosine similarity scores were:

- Rank 1: 0.7289
- Rank 2: 0.7068
- Rank 3: 0.7042

The first two passages demonstrated direct relevance to cybersecurity and information security risks. The visible preview of the third passage demonstrated mixed relevance.

These results represent a preliminary retrieval smoke test rather than comprehensive retrieval evaluation.

## 10. Known Limitations

- Embedding model revision is not explicitly pinned.
- Batch-size measurements were performed once per configuration.
- Interrupted corpus generation requires restarting the process.
- Artifact publication is not a multi-file atomic transaction.
- Structural validation does not establish semantic retrieval accuracy.
- Cross-company retrieval performance requires further evaluation.
- PostgreSQL vector ingestion and hybrid retrieval remain pending.

## 11. Next Phase

Integrate the validated embedding dataset with PostgreSQL and pgvector, preserving document metadata, source lineage and compatibility with the existing structured financial warehouse.