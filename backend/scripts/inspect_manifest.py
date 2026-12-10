
import json
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]

DOWNLOAD_DIR = PROJECT_ROOT / "data" / "downloads"

manifest_path = DOWNLOAD_DIR / "manifest.json"

with manifest_path.open("r", encoding="utf-8") as file:
    manifest = json.load(file)

filings = manifest["filings"]

print(f"Total filings: {len(filings)}")

print("\nFIRST MANIFEST RECORD")
print(json.dumps(filings[0], indent=4))


print("\nAVAILABLE FILINGS")

for filing in filings:

    ticker = filing["ticker"]
    report_date = filing["report_date"]

    local_path = DOWNLOAD_DIR / filing["local_path"]

    print(
        f"{ticker:6} | "
        f"{report_date} | "
        f"Exists: {local_path.is_file()}"
    )

from bs4 import BeautifulSoup

apple_filing = next(
    filing
    for filing in filings
    if filing["ticker"] == "AAPL"
    and filing["report_date"] == "2025-09-27"
)

filing_path = DOWNLOAD_DIR / apple_filing["local_path"]

soup = BeautifulSoup(
    filing_path.read_text(encoding="utf-8"),
    "xml",
)

metadata_tags = [
    "dei:DocumentFiscalYearFocus",
    "dei:DocumentFiscalPeriodFocus",
    "dei:DocumentPeriodEndDate",
    "dei:DocumentType",
    "dei:EntityRegistrantName",
]

print("\nDOCUMENT METADATA")

for tag_name in metadata_tags:

    matches = soup.find_all(
        "ix:nonNumeric",
        attrs={"name": tag_name},
    )

    values = [
        fact.get_text(strip=True)
        for fact in matches
    ]

    print(f"{tag_name}: {values}")

from datetime import date

report_date = apple_filing["report_date"]

print("\nANNUAL CONTEXT CANDIDATES")

for context in soup.find_all("context"):

    start = context.find("startDate")
    end = context.find("endDate")

    if start is None or end is None:
        continue

    start_date = start.get_text(strip=True)
    end_date = end.get_text(strip=True)

    if end_date != report_date:
        continue

    members = (
        context.find_all("explicitMember")
        + context.find_all("typedMember")
    )

    if members:
        continue

    duration = (
        date.fromisoformat(end_date)
        - date.fromisoformat(start_date)
    ).days + 1

    if 350 <= duration <= 380:
        print({
            "context_id": context.get("id"),
            "start_date": start_date,
            "end_date": end_date,
            "duration_days": duration,
        })

print("\nAVAILABLE FILINGS")

valid_count = 0
missing_count = 0

for filing in filings:

    ticker = filing["ticker"]
    report_date = filing["report_date"]

    local_path = DOWNLOAD_DIR / filing["local_path"]

    exists = local_path.is_file()

    if exists:
        valid_count += 1
    else:
        missing_count += 1

    print(
        f"{ticker:6} | "
        f"{report_date} | "
        f"Exists: {exists}"
    )

print("\nFILE VALIDATION SUMMARY")
print(f"Valid files: {valid_count}")
print(f"Missing files: {missing_count}")

