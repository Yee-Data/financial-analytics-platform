
import re
from pathlib import Path

from bs4 import BeautifulSoup

from rag.parsing.sections import (
    BLOCK_TAGS,
    TARGET_SECTIONS,
    detect_section_headings,
    resolve_section_boundaries,
    normalize_text,
)


def load_narrative_html(filing_path: Path):

    soup = BeautifulSoup(
        filing_path.read_bytes(),
        "xml"
    )

    for tag in soup.find_all([
        "script",
        "style",
        "ix:header",
        "ix:hidden",
    ]):
        tag.decompose()

    return soup


def is_noise(text):

    if not text:
        return True

    # Standalone page numbers
    if re.fullmatch(r"\d+", text):
        return True

    # Common navigation labels
    if text.casefold() in {
        "table of contents",
        "back to top",
        "index",
    }:
        return True

    return False


def extract_section_paragraphs(
    blocks,
    start_index,
    end_index,
):

    paragraphs = []
    selected_elements = set()

    for block in blocks[start_index + 1:end_index]:
        if any(
            parent is blocks[start_index]
            for parent in block.parents
        ):
                    continue

        # Tables are deferred in the initial version.
        if block.find_parent("table"):
            continue

        # Avoid extracting children of an
        # already selected paragraph.
        if any(
            id(parent) in selected_elements
            for parent in block.parents
        ):
            continue

        # Prefer paragraph-like blocks over
        # containers holding multiple blocks.
        if block.find(["div", "p", "h1", "h2",
                       "h3", "h4"]):
            continue

        text = normalize_text(
            block.get_text(" ", strip=True)
        )

        if is_noise(text):
            continue

        # Remove adjacent exact duplicates.
        if paragraphs and paragraphs[-1] == text:
            continue

        paragraphs.append(text)
        selected_elements.add(id(block))

    return paragraphs


def extract_document_sections(
    filing_path: Path,
    filing: dict,
    fiscal_year: int,
):

    soup = load_narrative_html(filing_path)

    blocks = soup.find_all(BLOCK_TAGS)

    headings = detect_section_headings(soup)

    boundaries = resolve_section_boundaries(headings)

    documents = []

    for section, boundary in boundaries.items():

        paragraphs = extract_section_paragraphs(
            blocks,
            boundary["start_index"],
            boundary["end_index"],
        )

        text = "\n\n".join(paragraphs)

        document = {
            "document_id": (
                f"{filing['accession_number']}"
                f"_item_{section}"
            ),
            "ticker": filing["ticker"],
            "cik": filing["cik"],
            "fiscal_year": fiscal_year,
            "form": filing["form"],
            "filing_date": filing["filing_date"],
            "report_date": filing["report_date"],
            "accession_number": filing[
                "accession_number"
            ],
            "section": section,
            "section_name": TARGET_SECTIONS[section],
            "section_title": boundary["title"],
            "source_url": filing["source_url"],
            "local_path": filing["local_path"],
            "start_block": boundary["start_index"],
            "end_block": boundary["end_index"],
            "paragraph_count": len(paragraphs),
            "word_count": len(text.split()),
            "character_count": len(text),
            "paragraphs": paragraphs,
            "text": text,
        }

        documents.append(document)

    return documents
