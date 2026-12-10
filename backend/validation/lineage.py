
from pathlib import Path
from decimal import Decimal, InvalidOperation

import pandas as pd

from extraction.metrics import METRIC_TAGS


# 1. Configure paths

PROJECT_ROOT = Path(__file__).resolve().parents[2]

STAGING_DIR = PROJECT_ROOT / "data" / "staging"
DOWNLOAD_DIR = PROJECT_ROOT / "data" / "downloads"


# 2. Load financial records and extraction evidence

financial_df = pd.read_csv(
    STAGING_DIR / "financial_performance.csv",
    dtype=str,
    keep_default_na=False,
)

evidence_df = pd.read_csv(
    STAGING_DIR / "extraction_evidence.csv",
    dtype=str,
    keep_default_na=False,
)


# 3. Create financial record lookup

financial_lookup = financial_df.set_index(
    "accession_number",
    verify_integrity=True,
).to_dict(orient="index")

results = []


# 4. Reusable validation function

def validate(row, rule_id, rule_name, condition):

    results.append({
        "ticker": row["ticker"],
        "fiscal_year": row["fiscal_year"],
        "accession_number": row["accession_number"],
        "metric": row["metric"],
        "rule_id": rule_id,
        "rule_name": rule_name,
        "status": "PASS" if condition else "FAIL",
    })


# 5. Reconstruct normalized evidence value

def reconstruct_value(row):

    raw_value = row["raw_value"].replace(",", "")

    value = Decimal(raw_value)

    scale = int(row["scale"] or "0")

    value *= Decimal(10) ** scale

    if row["sign"] == "-":
        value = -value

    return value


# 6. Validate every evidence record

for _, row in evidence_df.iterrows():

    accession = row["accession_number"]
    metric = row["metric"]

    financial = financial_lookup.get(accession)

    # DL01: Filing association

    validate(
        row, "DL01", "Valid filing association",
        financial is not None,
    )

    # DL02: Company consistency

    validate(
        row, "DL02", "Company consistency",
        financial is not None
        and row["ticker"] == financial["ticker"],
    )

    # DL03: Fiscal year consistency

    validate(
        row, "DL03", "Fiscal year consistency",
        financial is not None
        and row["fiscal_year"] == financial["fiscal_year"],
    )

    # DL04: Source URL consistency

    validate(
        row, "DL04", "Source URL consistency",
        financial is not None
        and bool(row["source_url"].strip())
        and row["source_url"] == financial["source_url"],
    )

    # DL05: Original source file exists

    source_path = DOWNLOAD_DIR / row["local_path"]

    validate(
        row, "DL05", "Source file exists",
        source_path.is_file(),
    )

    # DL06: Approved XBRL tag

    validate(
        row, "DL06", "Approved XBRL tag",
        row["tag"] in METRIC_TAGS.get(metric, []),
    )

    # DL07: Context identifier

    validate(
        row, "DL07", "Context identifier present",
        bool(row["context_id"].strip()),
    )

    # DL08: Reconstruct source value

    try:

        reconstructed = reconstruct_value(row)

        evidence_value = Decimal(row["value"])

        reconstruction_valid = (
            reconstructed.is_finite()
            and evidence_value.is_finite()
            and reconstructed == evidence_value
        )

    except (InvalidOperation, ValueError):

        reconstruction_valid = False

    validate(
        row, "DL08", "Source value reconstruction",
        reconstruction_valid,
    )

    # DL09: Evidence-to-financial consistency

    try:

        if financial is None:
            raise ValueError("Missing financial record")

        evidence_value = Decimal(row["value"])

        analytical_value = Decimal(financial[metric])

        if metric == "capital_expenditure":
            evidence_value = abs(evidence_value)

        values_match = (
            evidence_value.is_finite()
            and analytical_value.is_finite()
            and evidence_value == analytical_value
        )

    except (InvalidOperation, ValueError, KeyError):

        values_match = False

    validate(
        row, "DL09", "Evidence-to-financial consistency",
        values_match,
    )

    # DL10: Original fact identifier

    validate(
        row, "DL10", "Fact identifier present",
        bool(row["fact_id"].strip()),
    )


# 7. Generate lineage report

report_df = pd.DataFrame(results)

report_df.to_csv(
    STAGING_DIR / "lineage_validation_report.csv",
    index=False,
)


# 8. Calculate summary statistics

total_checks = len(report_df)

passed = int(report_df["status"].eq("PASS").sum())

failed = int(report_df["status"].eq("FAIL").sum())


# 9. Display failed checks

print("\nDATA LINEAGE VALIDATION")
print("=" * 65)

exceptions = report_df[
    report_df["status"] == "FAIL"
]

if exceptions.empty:

    print("No lineage exceptions detected.")

else:

    print(exceptions.to_string(index=False))


# 10. Display final summary

print("\n" + "=" * 65)
print("DATA LINEAGE SUMMARY")
print("=" * 65)

print(f"Evidence records: {len(evidence_df)}")
print(f"Total lineage checks: {total_checks}")
print(f"Passed checks: {passed}")
print(f"Failed checks: {failed}")

print("\nReport: lineage_validation_report.csv")

if failed:

    print("Lineage validation: FAILED")

    raise SystemExit(1)

print("Lineage validation: PASSED")
