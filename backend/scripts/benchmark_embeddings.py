
import json
import time
import random

from pathlib import Path

import numpy as np

from rag.embeddings.encoder import (
    get_embedding_model,
    encode_passages,
    encode_query,
)

from rag.config import EMBEDDING_DIMENSIONS


PROJECT_ROOT = Path(__file__).resolve().parents[2]

CHUNKS_PATH = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "chunks"
    / "financial_chunks.jsonl"
)


with CHUNKS_PATH.open(encoding="utf-8") as file:

    chunks = [
        json.loads(line)
        for line in file
        if line.strip()
    ]


if not chunks:
    raise ValueError("No financial chunks found")


rng = random.Random(42)

sample = rng.sample(
    chunks,
    min(128, len(chunks)),
)

passages = [
    chunk["text"]
    for chunk in sample
]


print("=" * 65)
print("FINANCIAL EMBEDDING BENCHMARK")
print("=" * 65)

print("Total corpus chunks:", len(chunks))
print("Benchmark sample:", len(sample))


# Load model separately from benchmark timing.

start = time.perf_counter()

model = get_embedding_model()

print(
    "Model loading time:",
    round(time.perf_counter() - start, 2),
    "seconds",
)


# Warm up the model.

encode_passages(passages[:8])


results = []

print("\nBATCH SIZE BENCHMARK")
print("-" * 65)


for batch_size in [8, 16, 32, 64]:

    start = time.perf_counter()

    vectors = encode_passages(
        passages,
        batch_size=batch_size,
    )

    elapsed = time.perf_counter() - start

    throughput = len(passages) / elapsed

    estimated_minutes = (
        len(chunks) / throughput / 60
    )

    results.append({
        "batch_size": batch_size,
        "elapsed": elapsed,
        "throughput": throughput,
        "estimated_minutes": estimated_minutes,
    })

    print(
        f"Batch {batch_size:2} | "
        f"Time: {elapsed:7.2f}s | "
        f"Chunks/sec: {throughput:6.2f} | "
        f"Corpus ETA: {estimated_minutes:.2f} min"
    )


best = max(
    results,
    key=lambda result: result["throughput"],
)


print("\nRECOMMENDED BATCH SIZE:", best["batch_size"])

print(
    "Estimated corpus encoding time:",
    round(best["estimated_minutes"], 2),
    "minutes",
)


# Real financial retrieval smoke test.

risk_chunks = [
    chunk for chunk in chunks
    if chunk["ticker"] == "MSFT"
    and chunk["fiscal_year"] == 2025
    and chunk["section"] == "1A"
]

if not risk_chunks:
    raise ValueError("Microsoft risk chunks missing")


risk_vectors = encode_passages(
    [chunk["text"] for chunk in risk_chunks],
    batch_size=best["batch_size"],
)


query = (
    "What cybersecurity threats and information "
    "security risks does Microsoft face?"
)

query_vector = encode_query(query)

scores = risk_vectors @ query_vector

ranking = np.argsort(scores)[::-1][:3]


print("\nREAL FINANCIAL RETRIEVAL TEST")
print("-" * 65)

print("Query:", query)
print("Candidate chunks:", len(risk_chunks))


for rank, index in enumerate(ranking, start=1):

    chunk = risk_chunks[index]

    print(
        f"\nRank {rank} | "
        f"Similarity: {scores[index]:.4f}"
    )

    print("Company:", chunk["ticker"])
    print("Fiscal year:", chunk["fiscal_year"])
    print("Section:", chunk["section_name"])
    print("Chunk ID:", chunk["chunk_id"])
    print("Source:", chunk["source_url"])

    print("\nPassage preview:")
    print(chunk["text"][:600])


raw_vector_bytes = (
    len(chunks)
    * EMBEDDING_DIMENSIONS
    * 4
)


print("\nSTORAGE ESTIMATE")
print("-" * 65)

print("Total vectors:", len(chunks))
print("Dimensions:", EMBEDDING_DIMENSIONS)

print(
    f"Raw vector storage: "
    f"{raw_vector_bytes / 1024**2:.2f} MiB"
)

print("\nEMBEDDING BENCHMARK COMPLETED")
