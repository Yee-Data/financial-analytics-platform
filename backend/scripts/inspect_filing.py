from decimal import Decimal
from pathlib import Path
from bs4 import BeautifulSoup

# Locate the project root
PROJECT_ROOT = Path(__file__).resolve().parents[2]

# Locate Apple's FY2025 filing
filing_path = (
    PROJECT_ROOT
    / "data"
    / "downloads"
    / "2025"
    / "aapl_10-k_2025-10-31_0000320193-25-000079.htm"
)

# Verify that the file exists
if not filing_path.is_file():
    raise FileNotFoundError(f"Filing not found: {filing_path}")

# Read the HTML document
html_content = filing_path.read_text(encoding="utf-8")

# Parse the HTML
soup = BeautifulSoup(html_content, "xml")

print("File loaded successfully")
print(f"Filename: {filing_path.name}")
print(f"File size: {filing_path.stat().st_size / 1024**2:.2f} MB")


# Find machine-readable numeric financial facts
facts = soup.find_all("ix:nonFraction")

print(f"\nTotal numeric XBRL facts: {len(facts)}")

# Inspect the first five facts
for fact in facts[:5]:
    print("-" * 50)
    print("Name:", fact.get("name"))
    print("Value:", fact.get_text(strip=True))
    print("Context:", fact.get("contextRef"))
    print("Unit:", fact.get("unitRef"))
    print("Scale:", fact.get("scale"))
    print("Sign:", fact.get("sign"))


# Inspect all operating income facts
operating_income_facts = [
    fact
    for fact in facts
    if fact.get("name") == "us-gaap:OperatingIncomeLoss"
]

print("\nOPERATING INCOME FACTS")
print(f"Matches found: {len(operating_income_facts)}")

for fact in operating_income_facts:
    print({
        "value": fact.get_text(strip=True),
        "context": fact.get("contextRef"),
        "unit": fact.get("unitRef"),
        "scale": fact.get("scale"),
        "sign": fact.get("sign"),
    })

# Discover XBRL reporting contexts
contexts = soup.find_all("context")

print("\nREPORTING CONTEXTS")
print(f"Total contexts: {len(contexts)}")

# Inspect selected contexts
target_contexts = ["c-1", "c-18", "c-19", "c-149", "c-154"]

for context_id in target_contexts:
    context = soup.find("context", id=context_id)

    if context is None:
        print(f"Context not found: {context_id}")
        continue

    print("-" * 50)
    print(context.prettify())

# Build a context lookup dictionary
context_lookup = {}

for context in contexts:
    context_id = context.get("id")

    start_date = context.find("startDate")
    end_date = context.find("endDate")
    instant = context.find("instant")

    members = (
        context.find_all("explicitMember")
        + context.find_all("typedMember")
    )

    context_lookup[context_id] = {
        "start_date": (
            start_date.get_text(strip=True)
            if start_date else None
        ),
        "end_date": (
            end_date.get_text(strip=True)
            if end_date else None
        ),
        "instant": (
            instant.get_text(strip=True)
            if instant else None
        ),
        "dimensions": [
            member.get_text(strip=True)
            for member in members
        ],
    }

print("\nCONTEXT LOOKUP RESULTS")

for context_id in target_contexts:
    print(context_id, context_lookup.get(context_id))

def normalize_value(fact):
    raw_value = fact.get_text(strip=True)

    # Remove thousands separators
    clean_value = raw_value.replace(",", "")

    # Convert to a precise numeric value
    value = Decimal(clean_value)

    # Read the scale attribute
    scale = int(fact.get("scale", "0"))

    # Apply the scale
    value = value * (Decimal(10) ** scale)

    # Apply the sign
    if fact.get("sign") == "-":
        value = -value

    return value

def extract_metric(
    tag_name,
    start_date,
    end_date,
    facts,
    context_lookup,
):
    matching_values = []

    for fact in facts:

        # Filter 1: Match the financial tag
        if fact.get("name") != tag_name:
            continue

        # Retrieve reporting context
        context_id = fact.get("contextRef")
        context = context_lookup.get(context_id)

        if context is None:
            continue

        # Filter 2: Match the annual reporting period
        if context["start_date"] != start_date:
            continue

        if context["end_date"] != end_date:
            continue

        # Filter 3: Exclude dimensional facts
        if context["dimensions"]:
            continue

        # Filter 4: Check the unit reference
        if fact.get("unitRef") != "usd":
            continue

        # Normalize and collect the value
        value = normalize_value(fact)
        matching_values.append(value)

    # Remove identical repeated values
    unique_values = set(matching_values)

    # Handle missing values
    if not unique_values:
        return None

    # Reject conflicting financial values
    if len(unique_values) > 1:
        raise ValueError(
            f"Conflicting values for {tag_name}: "
            f"{unique_values}"
        )

    return next(iter(unique_values))


operating_income = extract_metric(
    tag_name="us-gaap:OperatingIncomeLoss",
    start_date="2024-09-29",
    end_date="2025-09-27",
    facts=facts,
    context_lookup=context_lookup,
)

print("\nEXTRACTED FINANCIAL METRICS")
print(f"Operating income: {operating_income:,}")

assert operating_income == Decimal("133050000000")

print("Operating income validation: PASSED")


metric_tags = {
    "revenue":
        "us-gaap:RevenueFromContractWithCustomerExcludingAssessedTax",

    "operating_income":
        "us-gaap:OperatingIncomeLoss",

    "net_income":
        "us-gaap:NetIncomeLoss",

    "operating_cash_flow":
        "us-gaap:NetCashProvidedByUsedInOperatingActivities",

    "capital_expenditure":
        "us-gaap:PaymentsToAcquirePropertyPlantAndEquipment",
}

financial_record = {}

for metric_name, tag_name in metric_tags.items():

    value = extract_metric(
        tag_name=tag_name,
        start_date="2024-09-29",
        end_date="2025-09-27",
        facts=facts,
        context_lookup=context_lookup,
    )

    financial_record[metric_name] = value

print("\nAPPLE FY2025 FINANCIAL RECORD")

for metric, value in financial_record.items():
    if value is None:
        print(f"{metric}: NOT FOUND")
    else:
        print(f"{metric}: {value:,}")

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
