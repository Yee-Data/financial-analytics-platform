
import json
import hashlib
from pathlib import Path
from collections import Counter
from itertools import product
from urllib.parse import urlparse


EXPECTED_COMPANIES = {
    "AAPL", "MSFT", "NVDA", "AMZN", "GOOGL"
}

EXPECTED_YEARS = set(range(2021, 2026))

EXPECTED_SECTIONS = {"1", "1A", "7", "7A"}

REQUIRED_FIELDS = {
    "document_id",
    "ticker",
    "cik",
    "fiscal_year",
    "section",
    "section_name",
    "accession_number",
    "source_url",
    "local_path",
    "start_block",
    "end_block",
    "paragraph_count",
    "word_count",
    "character_count",
    "paragraphs",
    "text",
}


def validate_documents(document_dir, raw_dir):

    results = []
    documents = []

    def check(check_id, document_id, condition,
              message, severity="CRITICAL"):

        results.append({
            "check_id": check_id,
            "document_id": document_id,
            "severity": severity,
            "status": (
                "PASS" if condition else
                "WARN" if severity == "WARNING"
                else "FAIL"
            ),
            "message": message,
        })

    for path in sorted(document_dir.glob("*.json")):

        try:
            document = json.loads(
                path.read_text(encoding="utf-8")
            )

            if not isinstance(document, dict):
                raise ValueError("Expected JSON object")

            documents.append(document)

        except Exception as error:
            check(
                "DQ00", path.name, False,
                f"Invalid JSON: {error}"
            )

    check(
        "DQ01", "DATASET",
        len(documents) == 100,
        f"Document count: {len(documents)}"
    )

    ids = [
        d.get("document_id")
        for d in documents
    ]

    check(
        "DQ02", "DATASET",
        len(ids) == len(set(ids)),
        "Document identifiers must be unique"
    )

    expected = set(product(
        EXPECTED_COMPANIES,
        EXPECTED_YEARS,
        EXPECTED_SECTIONS,
    ))

    actual = {
        (
            d.get("ticker"),
            d.get("fiscal_year"),
            d.get("section"),
        )
        for d in documents
    }

    check(
        "DQ03", "DATASET",
        actual == expected
        and len(actual) == len(documents),
        f"Missing: {expected - actual}; "
        f"Unexpected: {actual - expected}"
    )

    content_hashes = Counter()

    for document in documents:

        doc_id = document.get(
            "document_id", "UNKNOWN"
        )

        missing = {
            field for field in REQUIRED_FIELDS
            if field not in document
            or document[field] is None
            or document[field] == ""
        }

        check(
            "DQ04", doc_id,
            not missing,
            f"Missing metadata: {missing}"
        )

        if missing:
            continue

        text = document["text"]
        paragraphs = document["paragraphs"]

        parsed_url = urlparse(
            document["source_url"]
        )

        check(
            "DQ05", doc_id,
            parsed_url.scheme == "https"
            and parsed_url.hostname in {
                "www.sec.gov", "sec.gov"
            }
            and parsed_url.path.startswith(
                "/Archives/edgar/data/"
            ),
            "SEC EDGAR source URL"
        )

        check(
            "DQ06", doc_id,
            bool(text.strip()),
            "Narrative must not be empty"
        )

        check(
            "DQ07", doc_id,
            len(text.split()) == document["word_count"],
            "Word count consistency"
        )

        check(
            "DQ08", doc_id,
            len(paragraphs) == document["paragraph_count"],
            "Paragraph count consistency"
        )

        check(
            "DQ09", doc_id,
            0 <= document["start_block"]
            < document["end_block"],
            "Section boundary ordering"
        )

        check(
            "DQ10", doc_id,
            document["word_count"] >= 100,
            f"Words: {document['word_count']}",
            "WARNING"
        )

        normalized = [
            " ".join(p.casefold().split())
            for p in paragraphs
        ]

        duplicates = (
            len(normalized) - len(set(normalized))
        )

        duplicate_ratio = (
            duplicates / len(normalized)
            if normalized else 0
        )

        check(
            "DQ11", doc_id,
            duplicate_ratio <= 0.10,
            f"Duplicate paragraph ratio: "
            f"{duplicate_ratio:.2%}",
            "WARNING"
        )

        content_hash = hashlib.sha256(
            text.encode("utf-8")
        ).hexdigest()

        content_hashes[content_hash] += 1

        source_path = (
            raw_dir / document["local_path"]
        )

        check(
            "DQ13", doc_id,
            source_path.is_file(),
            "Original SEC filing exists"
        )

        check(
            "DQ14", doc_id,
            text == "\n\n".join(paragraphs)
            and len(text)
            == document["character_count"],
            "Text and paragraph consistency"
        )

    duplicate_documents = sum(
        count - 1
        for count in content_hashes.values()
        if count > 1
    )

    check(
        "DQ12", "DATASET",
        duplicate_documents == 0,
        f"Duplicate documents: {duplicate_documents}",
        "WARNING"
    )

    return results
