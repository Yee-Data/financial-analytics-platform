
import csv

from pathlib import Path
from collections import Counter

from rag.embeddings.validation import (
    validate_embedding_artifacts,
)


PROJECT_ROOT = Path(__file__).resolve().parents[2]

PROCESSED_DIR = (
    PROJECT_ROOT / "data" / "processed"
)

CHUNKS_PATH = (
    PROCESSED_DIR
    / "chunks"
    / "financial_chunks.jsonl"
)

EMBEDDING_DIR = (
    PROCESSED_DIR / "embeddings"
)

REPORT_PATH = (
    EMBEDDING_DIR
    / "embedding_validation_report.csv"
)


def main():

    results = validate_embedding_artifacts(
        CHUNKS_PATH,
        EMBEDDING_DIR,
    )

    EMBEDDING_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    with REPORT_PATH.open(
        "w",
        newline="",
        encoding="utf-8",
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=[
                "check_id",
                "severity",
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

    print("=" * 70)
    print("EMBEDDING QUALITY VALIDATION")
    print("=" * 70)

    print("Total checks:", len(results))
    print("Passed:", counts["PASS"])
    print("Warnings:", counts["WARN"])
    print("Failed:", counts["FAIL"])

    print("\nVALIDATION BY CHECK")

    for check_id in sorted({
        result["check_id"]
        for result in results
    }):

        subset = [
            result
            for result in results
            if result["check_id"] == check_id
        ]

        passed = sum(
            result["status"] == "PASS"
            for result in subset
        )

        print(
            f"{check_id}: "
            f"{passed}/{len(subset)} passed"
        )

    print("\nEXCEPTIONS")

    exceptions = [
        result
        for result in results
        if result["status"] != "PASS"
    ]

    if not exceptions:
        print("None")

    for result in exceptions:

        print(
            result["check_id"],
            result["status"],
            result["message"],
        )

    print("\nReport:", REPORT_PATH)

    if counts["FAIL"]:

        print(
            "\nEMBEDDING QUALITY GATE: FAILED"
        )

        raise SystemExit(1)

    if counts["WARN"]:

        print(
            "\nEMBEDDING QUALITY GATE: "
            "PASSED WITH WARNINGS"
        )

    else:

        print(
            "\nEMBEDDING QUALITY GATE: PASSED"
        )


if __name__ == "__main__":
    main()
