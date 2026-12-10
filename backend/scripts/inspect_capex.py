
import json
from pathlib import Path

from extraction.parser import (
    load_filing,
    get_numeric_facts,
    build_context_lookup,
    resolve_annual_period,
    get_usd_unit_ids,
)

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DOWNLOAD_DIR = PROJECT_ROOT / "data" / "downloads"

with (DOWNLOAD_DIR / "manifest.json").open(
    encoding="utf-8"
) as file:
    filings = json.load(file)["filings"]


keywords = [
    "acquire",
    "capitalexpenditure",
    "propertyplant",
    "productiveassets",
    "capitalinvestment",
    "purchase",
    "equipment",
    "intangible",
    "additions",
    "capex",
]


for filing in filings:

    if filing["ticker"] != "NVDA":
        continue

    if filing["report_date"][:4] not in (
        "2021", "2022", "2023"):
        continue

    soup = load_filing(
        DOWNLOAD_DIR / filing["local_path"]
    )

    facts = get_numeric_facts(soup)
    contexts = build_context_lookup(soup)
    usd_units = get_usd_unit_ids(soup)

    start, end = resolve_annual_period(
        contexts,
        filing["report_date"],
        filing["cik"],
    )

    print("\n" + "=" * 60)
    print(filing["ticker"], filing["report_date"])
    print("=" * 60)

    seen = set()

    for fact in facts:

        tag = fact.get("name", "")
        context_id = fact.get("contextRef")
        context = contexts.get(context_id)

        if context is None:
            continue

        if context["entity"] != filing["cik"]:
            continue

        if context["start_date"] != start:
            continue

        if context["end_date"] != end:
            continue

        if context["dimensions"]:
            continue

        if fact.get("unitRef") not in usd_units:
            continue

        if not any(
            keyword in tag.lower()
            for keyword in keywords
        ):
            continue

        raw_value = fact.get_text(strip=True)
        scale = fact.get("scale", "0")
        sign = fact.get("sign")

        key = (tag, raw_value, scale, sign)

        if key in seen:
            continue

        seen.add(key)

        print(f"\nTag: {tag}")
        print(f"Raw value: {raw_value}")
        print(f"Scale: {scale}")
        print(f"Sign: {sign}")
        print(f"Context: {context_id}")
        print(f"Fact ID: {fact.get('id')}")
