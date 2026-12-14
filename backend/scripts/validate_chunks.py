
import csv

from pathlib import Path
from collections import Counter
from statistics import mean

from rag.chunking.validation import validate_chunks

from rag.config import EMBEDDING_DIMENSIONS


PROJECT_ROOT = Path(__file__).resolve().parents[2]

PROCESSED_DIR = (
    PROJECT_ROOT / "data" / "processed"
)

DOCUMENT_DIR = PROCESSED_DIR / "documents"

CHUNKS_PATH = (
    PROCESSED_DIR
    / "chunks"
    / "financial_chunks.jsonl"
)

REPORT_PATH = (
    PROCESSED_DIR
    / "chunks"
    / "chunk_validation_report.csv"
)


results, chunks = validate_chunks(
    DOCUMENT_DIR,
    CHUNKS_PATH,
)


with REPORT_PATH.open(
    "w", newline="", encoding="utf-8"
) as file:

    writer = csv.DictWriter(
        file,
        fieldnames=[
            "check_id",
            "entity",
            "status",
            "message",
        ],
    )

    writer.writeheader()
    writer.writerows(results)


counts = Counter(
    result["status"]
    for result in results
)

print("=" * 65)
print("CHUNK QUALITY VALIDATION REPORT")
print("=" * 65)

print("Total chunks:", len(chunks))
print("Total checks:", len(results))
print("Passed:", counts["PASS"])
print("Failed:", counts["FAIL"])


print("\nVALIDATION BY CHECK")

for check_id in sorted({
    result["check_id"]
    for result in results
}):

    subset = [
        result for result in results
        if result["check_id"] == check_id
    ]

    failures = sum(
        result["status"] == "FAIL"
        for result in subset
    )

    print(
        f"{check_id}: "
        f"{len(subset) - failures}/{len(subset)} passed"
    )


print("\nFAILED CHECKS")

for result in results:

    if result["status"] == "FAIL":

        print(
            result["check_id"],
            result["entity"],
            result["message"],
        )


if chunks:

    token_counts = [
        chunk["token_count"]
        for chunk in chunks
    ]

    vector_bytes = (
        len(chunks)
        * EMBEDDING_DIMENSIONS
        * 4
    )

    print("\nEMBEDDING READINESS")

    print("Chunks:", len(chunks))
    print("Minimum tokens:", min(token_counts))
    print("Maximum tokens:", max(token_counts))
    print("Average tokens:", round(mean(token_counts), 2))

    print(
        "Raw vector storage:",
        round(vector_bytes / 1024**2, 2),
        "MiB"
    )

print("\nReport:", REPORT_PATH)


if counts["FAIL"]:

    print("\nCHUNK QUALITY GATE: FAILED")
    raise SystemExit(1)

print("\nCHUNK QUALITY GATE: PASSED")
