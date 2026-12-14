
import csv
import json
from pathlib import Path

from extraction.parser import (
    load_filing,
    get_metadata,
)

from rag.parsing.narrative import (
    extract_document_sections,
)

from rag.parsing.sections import TARGET_SECTIONS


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

report = []

total_documents = 0
total_words = 0
total_paragraphs = 0

successful_filings = 0
partial_filings = 0
failed_filings = 0

print("Starting batch narrative extraction...")
print("Total filings:", len(manifest["filings"]))
print("=" * 70)


for filing in manifest["filings"]:

    ticker = filing["ticker"]
    accession = filing["accession_number"]
    fiscal_year = None

    try:

        filing_path = DATA_DIR / filing["local_path"]

        soup = load_filing(filing_path)

        fiscal_year = int(
            get_metadata(
                soup,
                "dei:DocumentFiscalYearFocus"
            )
        )

        del soup

        documents = extract_document_sections(
            filing_path=filing_path,
            filing=filing,
            fiscal_year=fiscal_year,
        )

        valid_documents = [
            document
            for document in documents
            if document["word_count"] > 0
        ]

        detected = {
            document["section"]
            for document in valid_documents
        }

        missing = set(TARGET_SECTIONS) - detected

        filing_words = 0
        filing_paragraphs = 0

        for document in valid_documents:

            filename = (
                f"{ticker}_{fiscal_year}_item_"
                f"{document['section']}.json"
            )

            output_path = OUTPUT_DIR / filename

            output_path.write_text(
                json.dumps(
                    document,
                    indent=2,
                    ensure_ascii=False
                ),
                encoding="utf-8"
            )

            filing_words += document["word_count"]

            filing_paragraphs += document[
                "paragraph_count"
            ]

        if not missing:
            status = "PASS"
            successful_filings += 1

        elif valid_documents:
            status = "PARTIAL"
            partial_filings += 1

        else:
            status = "FAIL"
            failed_filings += 1

        total_documents += len(valid_documents)
        total_words += filing_words
        total_paragraphs += filing_paragraphs

        report.append({
            "ticker": ticker,
            "fiscal_year": fiscal_year,
            "accession_number": accession,
            "expected_sections": len(TARGET_SECTIONS),
            "extracted_sections": len(valid_documents),
            "missing_sections": ",".join(sorted(missing)),
            "paragraph_count": filing_paragraphs,
            "word_count": filing_words,
            "status": status,
            "error": "",
        })

        print(
            f"[{status}] {ticker} FY{fiscal_year} | "
            f"Sections: {len(valid_documents)}/4 | "
            f"Words: {filing_words:,}"
        )

    except Exception as error:

        failed_filings += 1

        report.append({
            "ticker": ticker,
            "fiscal_year": fiscal_year,
            "accession_number": accession,
            "expected_sections": len(TARGET_SECTIONS),
            "extracted_sections": 0,
            "missing_sections": ",".join(TARGET_SECTIONS),
            "paragraph_count": 0,
            "word_count": 0,
            "status": "FAIL",
            "error": str(error),
        })

        print(
            f"[FAIL] {ticker} {accession}: {error}"
        )


report_path = (
    OUTPUT_DIR.parent
    / "narrative_extraction_report.csv"
)

with report_path.open(
    "w",
    newline="",
    encoding="utf-8"
) as file:

    writer = csv.DictWriter(
        file,
        fieldnames=[
            "ticker",
            "fiscal_year",
            "accession_number",
            "expected_sections",
            "extracted_sections",
            "missing_sections",
            "paragraph_count",
            "word_count",
            "status",
            "error",
        ]
    )

    writer.writeheader()
    writer.writerows(report)


expected_documents = (
    len(manifest["filings"])
    * len(TARGET_SECTIONS)
)

coverage = (
    total_documents / expected_documents * 100
)

print("\n" + "=" * 70)
print("BATCH NARRATIVE EXTRACTION SUMMARY")
print("=" * 70)

print("Total filings:", len(manifest["filings"]))
print("Successful filings:", successful_filings)
print("Partial filings:", partial_filings)
print("Failed filings:", failed_filings)

print("Expected documents:", expected_documents)
print("Extracted documents:", total_documents)

print(f"Total paragraphs: {total_paragraphs:,}")
print(f"Total words: {total_words:,}")
print(f"Extraction coverage: {coverage:.2f}%")

print("\nReport saved:", report_path)
