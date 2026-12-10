
import csv
import json
from pathlib import Path
from decimal import Decimal

import pytest

from extraction.parser import (
    load_filing,
    get_numeric_facts,
    get_metadata,
    build_context_lookup,
    resolve_annual_period,
    get_usd_unit_ids,
)

from extraction.metrics import extract_financial_record


# 1. Configure project paths

PROJECT_ROOT = Path(__file__).resolve().parents[2]

DOWNLOAD_DIR = PROJECT_ROOT / "data" / "downloads"

REFERENCE_PATH = (
    PROJECT_ROOT
    / "data"
    / "reference"
    / "financial_reference.csv"
)


# 2. Load reference financial values

with REFERENCE_PATH.open(
    encoding="utf-8-sig",
    newline="",
) as file:

    REFERENCE_RECORDS = list(csv.DictReader(file))


# 3. Load filing manifest

with (DOWNLOAD_DIR / "manifest.json").open(
    encoding="utf-8"
) as file:

    FILINGS = json.load(file)["filings"]


# 4. Extract real financial records once per test session

@pytest.fixture(scope="session")
def extracted_records():

    records = {}

    for filing in FILINGS:

        soup = load_filing(
            DOWNLOAD_DIR / filing["local_path"]
        )

        fiscal_year = get_metadata(
            soup, "dei:DocumentFiscalYearFocus"
        )

        key = (filing["ticker"], fiscal_year)

        if fiscal_year != "2025":
            continue

        facts = get_numeric_facts(soup)

        contexts = build_context_lookup(soup)

        start, end = resolve_annual_period(
            contexts,
            filing["report_date"],
            filing["cik"],
        )

        usd_units = get_usd_unit_ids(soup)

        record, evidence = extract_financial_record(
            facts,
            contexts,
            start,
            end,
            filing["cik"],
            usd_units,
        )

        if key in records:
            raise ValueError(f"Duplicate filing: {key}")

        records[key] = record

    return records


# 5. Verify reference dataset coverage

def test_reference_coverage():

    companies = {
        "AAPL", "MSFT", "NVDA", "AMZN", "GOOGL"
    }

    metrics = {
        "revenue",
        "operating_income",
        "net_income",
        "operating_cash_flow",
        "capital_expenditure",
    }

    expected_keys = {
        (ticker, "2025", metric)
        for ticker in companies
        for metric in metrics
    }

    actual_keys = {
        (
            row["ticker"],
            row["fiscal_year"],
            row["metric"],
        )
        for row in REFERENCE_RECORDS
    }

    assert len(REFERENCE_RECORDS) == 25
    assert actual_keys == expected_keys


# 6. Compare extracted values with reference values

@pytest.mark.parametrize(
    "reference",
    REFERENCE_RECORDS,
    ids=[
        f"{row['ticker']}-FY{row['fiscal_year']}-{row['metric']}"
        for row in REFERENCE_RECORDS
    ],
)
def test_real_filing_financial_metric(
    reference,
    extracted_records,
):

    key = (
        reference["ticker"],
        reference["fiscal_year"],
    )

    metric = reference["metric"]

    expected = Decimal(
        reference["expected_value"]
    )

    assert key in extracted_records

    actual = extracted_records[key][metric]

    assert actual is not None

    assert actual == expected, (
        f"{key} | {metric} | "
        f"Expected: {expected} | Actual: {actual}"
    )
