
import json
import hashlib

from pathlib import Path
from collections import defaultdict

import numpy as np

from rag.chunking.tokenizer import get_tokenizer


PROJECT_ROOT = Path(__file__).resolve().parents[2]

PROCESSED_DIR = (
    PROJECT_ROOT / "data" / "processed"
)

CHUNKS_PATH = (
    PROCESSED_DIR
    / "chunks"
    / "financial_chunks.jsonl"
)

VECTOR_PATH = (
    PROCESSED_DIR
    / "embeddings"
    / "embeddings.npy"
)

REPORT_PATH = (
    PROCESSED_DIR
    / "embeddings"
    / "duplicate_embedding_report.json"
)


with CHUNKS_PATH.open(
    encoding="utf-8"
) as file:

    chunks = [
        json.loads(line)
        for line in file
        if line.strip()
    ]


vectors = np.load(
    VECTOR_PATH,
    allow_pickle=False,
)

assert len(chunks) == len(vectors)

tokenizer = get_tokenizer()

groups = defaultdict(list)


for row, vector in enumerate(vectors):

    digest = hashlib.sha256(
        vector.tobytes()
    ).hexdigest()

    groups[digest].append(row)


report = []

equivalent_groups = 0

unexplained_groups = 0


print("=" * 65)
print("DUPLICATE EMBEDDING INVESTIGATION")
print("=" * 65)


for digest, rows in groups.items():

    if len(rows) < 2:
        continue

    content_hashes = {
        chunks[row]["content_hash"]
        for row in rows
    }

    if len(content_hashes) == 1:
        continue

    token_sequences = [
        tuple(
            tokenizer.encode(
                chunks[row]["text"],
                add_special_tokens=True,
                truncation=False,
                verbose=False,
            )
        )
        for row in rows
    ]

    equivalent = (
        len(set(token_sequences)) == 1
    )

    if equivalent:

        classification = "TOKEN_EQUIVALENT"

        equivalent_groups += 1

    else:

        classification = "REQUIRES_REVIEW"

        unexplained_groups += 1

    print("\n" + "-" * 65)

    print("Classification:", classification)

    print("Vector rows:", rows)

    print(
        "Distinct content hashes:",
        len(content_hashes),
    )

    records = []

    for row in rows:

        chunk = chunks[row]

        print(
            f"\nRow {row} | "
            f"{chunk['ticker']} | "
            f"FY{chunk['fiscal_year']} | "
            f"Item {chunk['section']}"
        )

        print("Chunk ID:", chunk["chunk_id"])

        print(
            "Preview:",
            repr(chunk["text"][:300]),
        )

        records.append({
            "vector_row": row,
            "chunk_id": chunk["chunk_id"],
            "ticker": chunk["ticker"],
            "fiscal_year": chunk["fiscal_year"],
            "section": chunk["section"],
            "content_hash": chunk["content_hash"],
            "text": chunk["text"],
        })

    report.append({
        "vector_hash": digest,
        "classification": classification,
        "records": records,
    })


REPORT_PATH.write_text(
    json.dumps(
        report,
        indent=2,
        ensure_ascii=False,
    ),
    encoding="utf-8",
)


print("\n" + "=" * 65)
print("INVESTIGATION SUMMARY")
print("=" * 65)

print(
    "Duplicate groups with distinct content:",
    len(report),
)

print(
    "Token-equivalent groups:",
    equivalent_groups,
)

print(
    "Unexplained groups:",
    unexplained_groups,
)

print("Report:", REPORT_PATH)


if unexplained_groups == 0:

    print("\nALL DUPLICATE GROUPS EXPLAINED")

else:

    print("\nMANUAL REVIEW REQUIRED")
