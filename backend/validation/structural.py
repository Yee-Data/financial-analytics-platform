
from pathlib import Path
from decimal import Decimal, InvalidOperation
import pandas as pd


# 1. Configure paths

PROJECT_ROOT = Path(__file__).resolve().parents[2]
STAGING_DIR = PROJECT_ROOT / "data" / "staging"


# 2. Load staging datasets

financial_df = pd.read_csv(
    STAGING_DIR / "financial_performance.csv",
    dtype=str,
)

evidence_df = pd.read_csv(
    STAGING_DIR / "extraction_evidence.csv",
    dtype=str,
)

errors_df = pd.read_csv(
    STAGING_DIR / "extraction_errors.csv",
    dtype=str,
)


# 3. Define expected data

EXPECTED_COMPANIES = {
    "AAPL", "MSFT", "NVDA", "AMZN", "GOOGL"
}

EXPECTED_YEARS = {
    "2021", "2022", "2023", "2024", "2025"
}

FINANCIAL_METRICS = [
    "revenue",
    "operating_income",
    "net_income",
    "operating_cash_flow",
    "capital_expenditure",
]

results = []


# 4. Create reusable validation function

def validate(rule, condition):

    passed = bool(condition)

    results.append({
        "rule": rule,
        "passed": passed,
    })

    status = "PASS" if passed else "FAIL"

    print(f"[{status}] {rule}")


def is_valid_number(value):

    try:
        return Decimal(str(value)).is_finite()

    except (InvalidOperation, ValueError):
        return False


# 5. Execute structural checks

print("\nSTRUCTURAL DATA VALIDATION")
print("=" * 60)

validate(
    "Expected financial record count",
    len(financial_df) == 25,
)

validate(
    "Expected company coverage",
    set(financial_df["ticker"]) == EXPECTED_COMPANIES,
)

validate(
    "Expected fiscal year coverage",
    set(financial_df["fiscal_year"]) == EXPECTED_YEARS,
)

validate(
    "Five records per company",
    financial_df.groupby("ticker").size().eq(5).all(),
)

validate(
    "No duplicate company-year records",
    not financial_df.duplicated(
        subset=["ticker", "fiscal_year"]
    ).any(),
)

validate(
    "No duplicate filing accession numbers",
    not financial_df["accession_number"].duplicated().any(),
)

validate(
    "No missing financial metrics",
    not financial_df[FINANCIAL_METRICS].isna().any().any(),
)

validate(
    "All financial metrics are numeric and finite",
    all(
        is_valid_number(value)
        for metric in FINANCIAL_METRICS
        for value in financial_df[metric]
    ),
)

validate(
    "All financial records use USD",
    financial_df["currency"].eq("USD").all(),
)

validate(
    "Expected evidence record count",
    len(evidence_df) == 125,
)

validate(
    "No duplicate metric evidence records",
    not evidence_df.duplicated(
        subset=["accession_number", "metric"]
    ).any(),
)


# 6. Validate metric-level evidence coverage

expected_evidence = {
    (accession, metric)
    for accession in financial_df["accession_number"]
    for metric in FINANCIAL_METRICS
}

actual_evidence = set(
    zip(
        evidence_df["accession_number"],
        evidence_df["metric"],
    )
)

validate(
    "Exact financial metric evidence coverage",
    actual_evidence == expected_evidence,
)

validate(
    "No orphan evidence records",
    set(evidence_df["accession_number"]).issubset(
        set(financial_df["accession_number"])
    ),
)

validate(
    "Zero extraction errors",
    len(errors_df) == 0,
)


# 7. Generate validation summary

passed_count = sum(
    result["passed"] for result in results
)

failed_count = len(results) - passed_count

print("\n" + "=" * 60)
print("DATA QUALITY SUMMARY")
print("=" * 60)

print(f"Total checks: {len(results)}")
print(f"Passed checks: {passed_count}")
print(f"Failed checks: {failed_count}")

print(
    f"Pass rate: "
    f"{passed_count / len(results) * 100:.2f}%"
)


# 8. Export validation report

pd.DataFrame(results).to_csv(
    STAGING_DIR / "structural_validation_report.csv",
    index=False,
)

if failed_count:
    raise SystemExit(1)

print("\nStructural validation completed successfully.")
