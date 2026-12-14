
import json
import re
from pathlib import Path

from bs4 import BeautifulSoup

from extraction.parser import get_metadata

from rag.parsing.sections import (
    identify_section,
    detect_section_headings,
    resolve_section_boundaries,
)


PROJECT_ROOT = Path(__file__).resolve().parents[2]

DATA_DIR = PROJECT_ROOT / "data" / "downloads"

manifest = json.loads(
    (DATA_DIR / "manifest.json").read_text(
        encoding="utf-8"
    )
)

filings = [
    filing
    for filing in manifest["filings"]
    if filing["ticker"] == "MSFT"
]

pattern = re.compile(
    r"^item\s*(1a|1b|1c|1|2|7a|7|8)\b",
    re.IGNORECASE
)


for filing in filings:

    filing_path = DATA_DIR / filing["local_path"]

    soup = BeautifulSoup(
        filing_path.read_bytes(),
        "xml"
    )

    fiscal_year = get_metadata(
        soup,
        "dei:DocumentFiscalYearFocus"
    )

    if fiscal_year not in {"2025", "2022", "2021"}:
        continue

    for tag in soup.find_all([
        "script",
        "style",
        "ix:header",
        "ix:hidden",
    ]):
        tag.decompose()

    print("\n" + "=" * 70)
    print(f"MICROSOFT FY{fiscal_year}")
    print("=" * 70)

    headings = detect_section_headings(soup)

    boundaries = resolve_section_boundaries(
        headings
    )

    print("\nCurrent parser headings:")

    for heading in headings:
        print(
            heading["block_index"],
            heading["section"],
            heading["title"]
        )

    print(
        "\nResolved sections:",
        sorted(boundaries)
    )

    print("\nRAW HEADING CANDIDATES:\n")

    blocks = soup.find_all([
        "div", "p", "span",
        "h1", "h2", "h3", "h4",
        "h5", "h6", "b", "strong",
        "a", "td", "tr", "font",
    ])

    for index, block in enumerate(blocks):

        text = " ".join(
            block.get_text(" ", strip=True).split()
        )

        if not text or len(text) > 250:
            continue

        if not pattern.match(text):
            continue

        parent = block.parent

        print("Index:", index)
        print("Tag:", block.name)
        print("Text:", text)

        print(
            "Pattern match:",
            identify_section(text)
        )

        print(
            "Inside table:",
            bool(block.find_parent("table"))
        )

        print(
            "Inside link:",
            bool(block.find_parent("a"))
        )

        print("ID:", block.get("id"))

        print(
            "Parent tag:",
            parent.name if parent else None
        )

        print(
            "Parent text:",
            parent.get_text(
                " ", strip=True
            )[:250] if parent else None
        )

        print(
            "HTML:",
            str(block)[:350]
        )

        print("-" * 60)
