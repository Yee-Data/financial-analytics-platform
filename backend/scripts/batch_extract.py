
import json
import pandas as pd

from pathlib import Path
from datetime import datetime, timezone

from extraction.parser import (
    load_filing,
    get_numeric_facts,
    get_metadata,
    build_context_lookup,
    resolve_annual_period,
    get_usd_unit_ids,
)

from extraction.metrics import (
    METRIC_TAGS,
    extract_financial_record,
)


# 1. Configure project paths

PROJECT_ROOT = Path(__file__).resolve().parents[2]

DOWNLOAD_DIR = PROJECT_ROOT / "data" / "downloads"
STAGING_DIR = PROJECT_ROOT / "data" / "staging"

STAGING_DIR.mkdir(parents=True, exist_ok=True)


# 2. Load manifest

with (DOWNLOAD_DIR / "manifest.json").open(
    encoding="utf-8"
) as file:
    filings = json.load(file)["filings"]


# 3. Initialize output collections

financial_records = []
evidence_records = []
error_records = []

success_count = 0
failure_count = 0

extracted_at = datetime.now(timezone.utc).isoformat()


# 4. Process each filing

for filing in filings:

    ticker = filing["ticker"]
    cik = filing["cik"]
    report_date = filing["report_date"]

    try:

        # Parse source document

        soup = load_filing(
            DOWNLOAD_DIR / filing["local_path"]
        )

        facts = get_numeric_facts(soup)
        contexts = build_context_lookup(soup)

        fiscal_year = get_metadata(
            soup,
            "dei:DocumentFiscalYearFocus",
        )

        company_name = get_metadata(
            soup,
            "dei:EntityRegistrantName",
        )

        start, end = resolve_annual_period(
            contexts,
            report_date,
            cik,
        )

        usd_units = get_usd_unit_ids(soup)

        if not facts or not fiscal_year or not usd_units:
            raise ValueError("Missing required filing data")


        # Extract financial metrics

        metrics, evidence = extract_financial_record(
            facts,
            contexts,
            start,
            end,
            cik,
            usd_units,
        )


        # Build financial record

        record = {
            "ticker": ticker,
            "company_name": company_name,
            "cik": cik,
            "fiscal_year": int(fiscal_year),
            "period_start": start,
            "period_end": end,
            "filing_date": filing["filing_date"],
            "accession_number": filing["accession_number"],
            "currency": "USD",
            **metrics,
            "source_url": filing["source_url"],
            "extracted_at": extracted_at,
        }


        # Identify missing metrics

        missing_metrics = [
            name
            for name, value in metrics.items()
            if value is None
        ]


        # Build metric-level evidence

        filing_evidence = []

        for metric_name, result in evidence.items():

            if result is None:
                continue

            evidence_record = {
                "ticker": ticker,
                "fiscal_year": int(fiscal_year),
                "accession_number": filing["accession_number"],
                "metric": metric_name,
                **result,
                "source_url": filing["source_url"],
                "local_path": filing["local_path"],
            }

            filing_evidence.append(evidence_record)


        # Store completed records

        financial_records.append(record)
        evidence_records.extend(filing_evidence)

        success_count += 1

        print(
            f"{ticker:6} | "
            f"FY{fiscal_year} | "
            f"Metrics: "
            f"{len(metrics) - len(missing_metrics)}"
            f"/{len(metrics)} | "
            f"Missing: {missing_metrics}"
        )


    except Exception as error:

        failure_count += 1

        error_records.append({
            "ticker": ticker,
            "report_date": report_date,
            "accession_number": filing["accession_number"],
            "error_type": type(error).__name__,
            "error_message": str(error),
        })

        print(
            f"FAILED | {ticker} | "
            f"{report_date} | {error}"
        )


# 5. Convert records into DataFrames

financial_df = pd.DataFrame(financial_records)
evidence_df = pd.DataFrame(evidence_records)

errors_df = pd.DataFrame(
    error_records,
    columns=[
        "ticker",
        "report_date",
        "accession_number",
        "error_type",
        "error_message",
    ],
)


# 6. Export staging files

financial_df.to_csv(
    STAGING_DIR / "financial_performance.csv",
    index=False,
)

evidence_df.to_csv(
    STAGING_DIR / "extraction_evidence.csv",
    index=False,
)

errors_df.to_csv(
    STAGING_DIR / "extraction_errors.csv",
    index=False,
)


# 7. Calculate completeness

expected_metrics = len(filings) * len(METRIC_TAGS)
extracted_metrics = len(evidence_records)

completeness = (
    extracted_metrics / expected_metrics
) * 100


# 8. Print batch summary

print("\n" + "=" * 50)
print("FINANCIAL EXTRACTION SUMMARY")
print("=" * 50)

print(f"Total filings: {len(filings)}")
print(f"Processed filings: {success_count}")
print(f"Failed filings: {failure_count}")

print(f"Financial records: {len(financial_records)}")
print(f"Expected metrics: {expected_metrics}")
print(f"Extracted metrics: {extracted_metrics}")

print(f"Completeness: {completeness:.2f}%")

print(f"\nOutput directory: {STAGING_DIR}")

print("\nGenerated files:")
print("financial_performance.csv")
print("extraction_evidence.csv")
print("extraction_errors.csv")
