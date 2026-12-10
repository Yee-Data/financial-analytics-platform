
import csv
import json

from pathlib import Path
from datetime import date, datetime
from decimal import Decimal


PROJECT_ROOT = Path(__file__).resolve().parents[2]

STAGING_DIR = PROJECT_ROOT / "data" / "staging"
MANIFEST_PATH = (
    PROJECT_ROOT / "data" / "downloads" / "manifest.json"
)

METRICS = (
    "revenue",
    "operating_income",
    "net_income",
    "operating_cash_flow",
    "capital_expenditure",
)

EXPECTED_COMPANIES = {
    "AAPL", "MSFT", "NVDA", "AMZN", "GOOGL"
}

EXPECTED_YEARS = set(range(2021, 2026))


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read_csv(path):
    if not path.is_file():
        raise FileNotFoundError(path)

    with path.open(
        encoding="utf-8-sig", newline=""
    ) as file:
        return list(csv.DictReader(file))


def read_manifest():
    with MANIFEST_PATH.open(encoding="utf-8") as file:
        return json.load(file)["filings"]


def parse_amount(value):
    amount = Decimal(value)

    require(
        amount.is_finite(),
        f"Invalid financial amount: {value}",
    )

    return amount


def read_staging_data():
    financial = read_csv(
        STAGING_DIR / "financial_performance.csv"
    )

    evidence = read_csv(
        STAGING_DIR / "extraction_evidence.csv"
    )

    errors = read_csv(
        STAGING_DIR / "extraction_errors.csv"
    )

    manifest = read_manifest()

    return financial, evidence, manifest, errors


def validate_staging(
    financial, evidence, manifest, errors
):
    require(len(financial) == 25,
            "Expected 25 financial records")

    require(len(evidence) == 125,
            "Expected 125 evidence records")

    require(len(manifest) == 25,
            "Expected 25 manifest records")

    require(not errors,
            "Extraction errors detected")

    expected_keys = {
        (ticker, year)
        for ticker in EXPECTED_COMPANIES
        for year in EXPECTED_YEARS
    }

    financial_keys = {
        (row["ticker"], int(row["fiscal_year"]))
        for row in financial
    }

    require(
        financial_keys == expected_keys,
        "Invalid company-year coverage",
    )

    financial_lookup = {
        row["accession_number"]: row
        for row in financial
    }

    manifest_lookup = {
        row["accession_number"]: row
        for row in manifest
    }

    require(
        len(financial_lookup) == 25,
        "Duplicate financial accession numbers",
    )

    require(
        len(manifest_lookup) == 25,
        "Duplicate manifest accession numbers",
    )

    require(
        financial_lookup.keys() == manifest_lookup.keys(),
        "Financial and manifest filings do not match",
    )

    expected_evidence = {
        (accession, metric)
        for accession in financial_lookup
        for metric in METRICS
    }

    actual_evidence = {
        (row["accession_number"], row["metric"])
        for row in evidence
    }

    require(
        actual_evidence == expected_evidence,
        "Missing, duplicate or invalid evidence",
    )

    for row in financial:
        accession = row["accession_number"]
        filing = manifest_lookup[accession]

        require(row["currency"] == "USD",
                "Invalid currency")

        require(row["ticker"] == filing["ticker"],
                "Ticker mismatch")

        require(row["cik"] == filing["cik"],
                "CIK mismatch")

        require(
            row["period_end"] == filing["report_date"],
            "Reporting date mismatch",
        )

        require(
            row["filing_date"] == filing["filing_date"],
            "Filing date mismatch",
        )

        require(
            row["source_url"] == filing["source_url"],
            "Source URL mismatch",
        )

        require(filing["form"] == "10-K",
                "Invalid filing type")

        for metric in METRICS:
            require(
                bool(row.get(metric)),
                f"Missing metric: {metric}",
            )

            parse_amount(row[metric])

        require(
            parse_amount(row["revenue"]) > 0,
            "Revenue must be positive",
        )

        require(
            parse_amount(row["capital_expenditure"]) >= 0,
            "CapEx must be non-negative",
        )

    for row in evidence:
        accession = row["accession_number"]
        financial_row = financial_lookup[accession]
        filing = manifest_lookup[accession]

        require(
            row["ticker"] == financial_row["ticker"],
            "Evidence ticker mismatch",
        )

        require(
            row["fiscal_year"]
            == financial_row["fiscal_year"],
            "Evidence fiscal year mismatch",
        )

        require(
            row["source_url"] == filing["source_url"],
            "Evidence source URL mismatch",
        )

        require(
            row["local_path"] == filing["local_path"],
            "Evidence source path mismatch",
        )

        source_value = parse_amount(row["value"])

        analytical_value = (
            abs(source_value)
            if row["metric"] == "capital_expenditure"
            else source_value
        )

        require(
            analytical_value
            == parse_amount(financial_row[row["metric"]]),
            f"Evidence value mismatch: {accession}",
        )

    return manifest_lookup


def prepare_staging_data():
    financial, evidence, manifest, errors = (
        read_staging_data()
    )

    manifest_lookup = validate_staging(
        financial, evidence, manifest, errors
    )

    for row in financial:
        row["fiscal_year"] = int(row["fiscal_year"])

        for column in (
            "period_start",
            "period_end",
            "filing_date",
        ):
            row[column] = date.fromisoformat(row[column])

        row["extracted_at"] = datetime.fromisoformat(
            row["extracted_at"]
        )

        for metric in METRICS:
            row[metric] = parse_amount(row[metric])

    for row in evidence:
        row["fiscal_year"] = int(row["fiscal_year"])
        row["value"] = parse_amount(row["value"])
        row["scale"] = int(row["scale"])
        row["sign"] = row["sign"] or None

    return financial, evidence, manifest_lookup
