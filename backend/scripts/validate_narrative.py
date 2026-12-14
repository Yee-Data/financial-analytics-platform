
import csv
from pathlib import Path
from collections import Counter

from rag.parsing.validation import (
    validate_documents
)


PROJECT_ROOT = Path(__file__).resolve().parents[2]

DOCUMENT_DIR = (
    PROJECT_ROOT / "data" / "processed" / "documents"
)

RAW_DIR = PROJECT_ROOT / "data" / "downloads"

REPORT_PATH = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "narrative_validation_report.csv"
)


results = validate_documents(
    DOCUMENT_DIR,
    RAW_DIR
)

with REPORT_PATH.open(
    "w", newline="", encoding="utf-8"
) as file:

    writer = csv.DictWriter(
        file,
        fieldnames=[
            "check_id",
            "document_id",
            "severity",
            "status",
            "message",
        ]
    )

    writer.writeheader()
    writer.writerows(results)


counts = Counter(
    result["status"]
    for result in results
)

print("=" * 65)
print("NARRATIVE DATA QUALITY REPORT")
print("=" * 65)

print("Total checks:", len(results))
print("Passed:", counts["PASS"])
print("Warnings:", counts["WARN"])
print("Failed:", counts["FAIL"])

print("\nISSUES DETECTED")
print("-" * 65)

for result in results:

    if result["status"] != "PASS":

        print(
            f"[{result['status']}] "
            f"{result['check_id']} | "
            f"{result['document_id']} | "
            f"{result['message']}"
        )

print("\nReport saved:", REPORT_PATH)

if counts["FAIL"] == 0:
    print("\nSTRUCTURAL QUALITY GATE: PASSED")
else:
    print("\nSTRUCTURAL QUALITY GATE: FAILED")

    raise SystemExit(1)
