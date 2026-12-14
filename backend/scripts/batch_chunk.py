
import csv
import json

from pathlib import Path
from collections import Counter
from statistics import mean

from rag.chunking.chunker import chunk_document

from rag.chunking.metadata import (
    enrich_document_chunks,
)

from rag.config import CHUNK_MAX_TOKENS


PROJECT_ROOT = Path(__file__).resolve().parents[2]

DOCUMENT_DIR = (
    PROJECT_ROOT / "data" / "processed" / "documents"
)

OUTPUT_DIR = (
    PROJECT_ROOT / "data" / "processed" / "chunks"
)

OUTPUT_DIR.mkdir(
    parents=True,
    exist_ok=True,
)

CHUNKS_PATH = OUTPUT_DIR / "financial_chunks.jsonl"

TEMP_PATH = OUTPUT_DIR / "financial_chunks.tmp"

REPORT_PATH = OUTPUT_DIR / "chunking_report.csv"


paths = sorted(DOCUMENT_DIR.glob("*.json"))

assert len(paths) == 100, (
    f"Expected 100 documents, found {len(paths)}"
)

report = []
seen_ids = set()
token_counts = []

company_counts = Counter()
section_counts = Counter()

total_source_words = 0

print("=" * 70)
print("BATCH FINANCIAL DOCUMENT CHUNKING")
print("=" * 70)


with TEMP_PATH.open(
    "w", encoding="utf-8"
) as output:

    for path in paths:

        try:

            document = json.loads(
                path.read_text(encoding="utf-8")
            )

            chunks = chunk_document(document)

            enriched = enrich_document_chunks(
                document,
                chunks,
            )

            if not enriched:
                raise ValueError("No chunks generated")

            local_ids = [
                chunk["chunk_id"]
                for chunk in enriched
            ]

            if len(local_ids) != len(set(local_ids)):
                raise ValueError("Duplicate local chunk IDs")

            if seen_ids.intersection(local_ids):
                raise ValueError("Duplicate global chunk IDs")

            counts = [
                chunk["token_count"]
                for chunk in enriched
            ]

            if not all(
                0 < count <= CHUNK_MAX_TOKENS
                for count in counts
            ):
                raise ValueError("Invalid token count")

            for chunk in enriched:

                output.write(
                    json.dumps(
                        chunk,
                        ensure_ascii=False,
                    ) + "\n"
                )

            seen_ids.update(local_ids)

            token_counts.extend(counts)

            company_counts[
                document["ticker"]
            ] += len(enriched)

            section_counts[
                document["section"]
            ] += len(enriched)

            total_source_words += document["word_count"]

            report.append({
                "file": path.name,
                "document_id": document["document_id"],
                "ticker": document["ticker"],
                "fiscal_year": document["fiscal_year"],
                "section": document["section"],
                "source_words": document["word_count"],
                "chunks": len(enriched),
                "min_tokens": min(counts),
                "max_tokens": max(counts),
                "avg_tokens": round(mean(counts), 2),
                "status": "PASS",
                "error": "",
            })

            print(
                f"[PASS] {path.stem:25} | "
                f"Chunks: {len(enriched):4} | "
                f"Max tokens: {max(counts)}"
            )

        except Exception as error:

            report.append({
                "file": path.name,
                "status": "FAIL",
                "error": str(error),
            })

            print(
                f"[FAIL] {path.name}: {error}"
            )


fields = [
    "file",
    "document_id",
    "ticker",
    "fiscal_year",
    "section",
    "source_words",
    "chunks",
    "min_tokens",
    "max_tokens",
    "avg_tokens",
    "status",
    "error",
]


with REPORT_PATH.open(
    "w", newline="", encoding="utf-8"
) as file:

    writer = csv.DictWriter(
        file,
        fieldnames=fields,
    )

    writer.writeheader()
    writer.writerows(report)


statuses = Counter(
    row["status"]
    for row in report
)


print("\n" + "=" * 70)
print("BATCH CHUNKING SUMMARY")
print("=" * 70)

print("Documents processed:", len(report))
print("Successful documents:", statuses["PASS"])
print("Failed documents:", statuses["FAIL"])

print(f"Source words: {total_source_words:,}")
print(f"Total chunks: {len(seen_ids):,}")
print(f"Unique chunk IDs: {len(seen_ids):,}")


if token_counts:

    print("Minimum tokens:", min(token_counts))
    print("Maximum tokens:", max(token_counts))

    print(
        "Average tokens:",
        round(mean(token_counts), 2)
    )

    print(
        f"Total chunk tokens: "
        f"{sum(token_counts):,}"
    )


print("\nCHUNKS BY COMPANY")

for ticker, count in sorted(company_counts.items()):
    print(f"{ticker}: {count:,}")


print("\nCHUNKS BY SECTION")

for section, count in sorted(section_counts.items()):
    print(f"Item {section}: {count:,}")


print("\nReport:", REPORT_PATH)


if statuses["FAIL"] or statuses["PASS"] != 100:

    TEMP_PATH.unlink(missing_ok=True)

    print("\nBATCH CHUNKING FAILED")
    print("Existing published dataset preserved")

    raise SystemExit(1)


TEMP_PATH.replace(CHUNKS_PATH)

size_mb = (
    CHUNKS_PATH.stat().st_size / 1024**2
)

print("\nChunk dataset:", CHUNKS_PATH)
print(f"Dataset size: {size_mb:.2f} MiB")

print("\nBATCH CHUNKING COMPLETED SUCCESSFULLY")
