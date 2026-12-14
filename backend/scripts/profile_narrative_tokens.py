
import json
import math

from pathlib import Path
from statistics import mean, median

from rag.chunking.tokenizer import count_tokens

from rag.config import (
    CHUNK_MAX_TOKENS,
    CHUNK_OVERLAP_TOKENS,
)


PROJECT_ROOT = Path(__file__).resolve().parents[2]

DOCUMENT_DIR = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "documents"
)

document_counts = []
paragraph_counts = []

total_words = 0
estimated_chunks = 0

stride = (
    CHUNK_MAX_TOKENS
    - CHUNK_OVERLAP_TOKENS
)

paths = sorted(DOCUMENT_DIR.glob("*.json"))

assert len(paths) == 100, (
    f"Expected 100 documents, found {len(paths)}"
)

print("=" * 70)
print("FINANCIAL NARRATIVE TOKEN PROFILING")
print("=" * 70)


for path in paths:

    document = json.loads(
        path.read_text(encoding="utf-8")
    )

    tokens = count_tokens(document["text"])

    document_counts.append(tokens)

    total_words += document["word_count"]

    paragraph_counts.extend(
        count_tokens(paragraph)
        for paragraph in document["paragraphs"]
    )

    chunks = 1 + math.ceil(
        max(0, tokens - CHUNK_MAX_TOKENS)
        / stride
    )

    estimated_chunks += chunks

    print(
        f"{document['ticker']} "
        f"FY{document['fiscal_year']} "
        f"Item {document['section']:3} | "
        f"Tokens: {tokens:7,} | "
        f"Estimated chunks: {chunks:4}"
    )


oversized_paragraphs = sum(
    count > CHUNK_MAX_TOKENS
    for count in paragraph_counts
)

print("\n" + "=" * 70)
print("CORPUS TOKEN PROFILE")
print("=" * 70)

print("Documents:", len(document_counts))

print(f"Total words: {total_words:,}")

print(f"Total tokens: {sum(document_counts):,}")

print(f"Total paragraphs: {len(paragraph_counts):,}")

print(f"Minimum document tokens: {min(document_counts):,}")

print(f"Maximum document tokens: {max(document_counts):,}")

print(f"Average document tokens: {mean(document_counts):,.2f}")

print(f"Median document tokens: {median(document_counts):,.2f}")

print(f"Average paragraph tokens: {mean(paragraph_counts):,.2f}")

print(f"Maximum paragraph tokens: {max(paragraph_counts):,}")

print("Oversized paragraphs:", oversized_paragraphs)

print(f"Estimated chunks: {estimated_chunks:,}")

print("\nTOKEN PROFILING COMPLETE")
