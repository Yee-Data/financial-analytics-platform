
import json
from pathlib import Path

from rag.parsing.narrative import (
    extract_document_sections,
)


PROJECT_ROOT = Path(__file__).resolve().parents[2]

DATA_DIR = PROJECT_ROOT / "data" / "downloads"

OUTPUT_DIR = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "documents"
)

OUTPUT_DIR.mkdir(
    parents=True,
    exist_ok=True
)

manifest = json.loads(
    (DATA_DIR / "manifest.json").read_text(
        encoding="utf-8"
    )
)

filing = next(
    record
    for record in manifest["filings"]
    if record["ticker"] == "AAPL"
    and record["report_date"].startswith("2025")
)

filing_path = DATA_DIR / filing["local_path"]

documents = extract_document_sections(
    filing_path=filing_path,
    filing=filing,
    fiscal_year=2025,
)

print("Company:", filing["ticker"])
print("Fiscal year: 2025")

print("\n=== EXTRACTED DOCUMENTS ===")

for document in documents:

    print("\n" + "=" * 70)

    print("Section:", document["section"])
    print("Title:", document["section_title"])
    print("Paragraphs:", document["paragraph_count"])
    print("Words:", document["word_count"])
    print("Characters:", document["character_count"])

    print("\nTEXT PREVIEW:\n")
    print(document["text"][:1000])

    output_path = OUTPUT_DIR / (
        f"AAPL_2025_item_"
        f"{document['section']}.json"
    )

    output_path.write_text(
        json.dumps(
            document,
            indent=2,
            ensure_ascii=False
        ),
        encoding="utf-8"
    )

    print("\nSaved:", output_path.name)


total_words = sum(
    document["word_count"]
    for document in documents
)

total_paragraphs = sum(
    document["paragraph_count"]
    for document in documents
)

print("\n=== EXTRACTION SUMMARY ===")

print("Documents:", len(documents))
print("Total paragraphs:", total_paragraphs)
print("Total words:", total_words)

assert len(documents) == 4

assert {
    document["section"]
    for document in documents
} == {"1", "1A", "7", "7A"}

assert all(
    document["word_count"] > 0
    for document in documents
)

assert all(
    document["source_url"]
    for document in documents
)

print("\nNarrative extraction smoke test PASSED.")
