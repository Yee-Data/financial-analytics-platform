
import json
from pathlib import Path

from bs4 import BeautifulSoup

from rag.parsing.sections import (
    TARGET_SECTIONS,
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

filing = next(
    record
    for record in manifest["filings"]
    if record["ticker"] == "AAPL"
    and record["report_date"].startswith("2025")
)

filing_path = DATA_DIR / filing["local_path"]

soup = BeautifulSoup(
    filing_path.read_bytes(),
    "xml"
)

for tag in soup.find_all([
    "script",
    "style",
    "ix:header",
    "ix:hidden"
]):
    tag.decompose()


headings = detect_section_headings(soup)

print("Company:", filing["ticker"])
print("Report date:", filing["report_date"])

print("\n=== DETECTED HEADINGS ===\n")

for heading in headings:

    print(
        heading["block_index"],
        heading["section"],
        heading["title"]
    )


boundaries = resolve_section_boundaries(headings)

print("\n=== TARGET SECTION BOUNDARIES ===\n")

for section, result in boundaries.items():

    print("Section:", section)
    print("Title:", result["title"])
    print("Start:", result["start_index"])
    print("End:", result["end_index"])
    print("Block span:", result["block_span"])
    print("-" * 60)


missing = set(TARGET_SECTIONS) - set(boundaries)

print("\nExpected sections:", len(TARGET_SECTIONS))
print("Detected sections:", len(boundaries))
print("Missing sections:", sorted(missing))

assert not missing, f"Missing sections: {missing}"

print("\nSection detection test PASSED.")
