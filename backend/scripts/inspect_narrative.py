
import json
import re
from pathlib import Path
from bs4 import BeautifulSoup

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_ROOT / "data" / "downloads"

# Load filing manifest
manifest = json.loads(
    (DATA_DIR / "manifest.json").read_text(
        encoding="utf-8"
    )
)

# Select Apple's FY2025 filing
filing = next(
    record
    for record in manifest["filings"]
    if record["ticker"] == "AAPL"
    and record["report_date"].startswith("2025")
)

filing_path = DATA_DIR / filing["local_path"]

print("Ticker:", filing["ticker"])
print("Report date:", filing["report_date"])
print("File:", filing_path)
print("File size:", filing_path.stat().st_size)

# Parse HTML
soup = BeautifulSoup(
    filing_path.read_bytes(),
    "xml"
)

# Remove non-narrative elements
for tag in soup.find_all([
    "script",
    "style",
    "ix:header",
    "ix:hidden"
]):
    tag.decompose()

# Inspect text blocks
blocks = soup.find_all([
    "div",
    "p",
    "span",
    "h1",
    "h2",
    "h3",
    "h4"
])

print("\nTotal candidate blocks:", len(blocks))

pattern = re.compile(
    r"^item\s+(1a|1b|1c|1|2|7a|7|8)\b",
    re.IGNORECASE
)

print("\n=== POTENTIAL SECTION HEADINGS ===\n")

matches = 0

for index, block in enumerate(blocks):

    text = " ".join(
        block.get_text(" ", strip=True).split()
    )

    if not text or len(text) > 250:
        continue

    if pattern.match(text):

        matches += 1

        print(f"Block index: {index}")
        print(f"HTML tag: {block.name}")
        print(f"Text: {text}")
        print(f"Element ID: {block.get('id')}")
        print(f"Inside link: {bool(block.find_parent('a'))}")
        print("-" * 60)

print("\nTotal heading candidates:", matches)
