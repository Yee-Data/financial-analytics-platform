
from pathlib import Path
from decimal import Decimal
import pandas as pd


# 1. Configure file paths

PROJECT_ROOT = Path(__file__).resolve().parents[2]

STAGING_DIR = PROJECT_ROOT / "data" / "staging"
REFERENCE_DIR = PROJECT_ROOT / "data" / "reference"


# 2. Load datasets

financial_df = pd.read_csv(
    STAGING_DIR / "financial_performance.csv",
    dtype=str,
)

reference_df = pd.read_csv(
    REFERENCE_DIR / "financial_reference.csv",
    dtype=str,
)


# 3. Define expected reconciliation scope

COMPANIES = ["AAPL", "MSFT", "NVDA", "AMZN", "GOOGL"]

METRICS = [
    "revenue",
    "operating_income",
    "net_income",
    "operating_cash_flow",
    "capital_expenditure",
]

KEYS = ["ticker", "fiscal_year", "metric"]

expected_keys = {
    (ticker, "2025", metric)
    for ticker in COMPANIES
    for metric in METRICS
}


# 4. Validate reference dataset

if reference_df[KEYS].isna().any().any():
    raise ValueError("Missing reference identifiers")

if reference_df.duplicated(subset=KEYS).any():
    raise ValueError("Duplicate reference records detected")

actual_keys = set(
    reference_df[KEYS].itertuples(
        index=False,
        name=None,
    )
)

if actual_keys != expected_keys:
    raise ValueError("Incorrect reference dataset coverage")

if not reference_df["currency"].eq("USD").all():
    raise ValueError("Invalid reference currency")

if reference_df["expected_value"].isna().any():
    raise ValueError("Missing reference financial values")


# 5. Convert wide financial data to long format

financial_long = financial_df.melt(
    id_vars=["ticker", "fiscal_year", "currency"],
    value_vars=METRICS,
    var_name="metric",
    value_name="actual_value",
)

financial_long = financial_long.rename(
    columns={"currency": "actual_currency"}
)


# 6. Join reference and extracted data

comparison_df = reference_df.merge(
    financial_long,
    on=KEYS,
    how="left",
    validate="one_to_one",
)


# 7. Compare financial values

results = []

print("\nFINANCIAL STATEMENT RECONCILIATION")
print("=" * 70)

for _, row in comparison_df.iterrows():

    expected = Decimal(row["expected_value"])

    actual = None
    difference = None

    if pd.notna(row["actual_value"]):
        actual = Decimal(row["actual_value"])

    if not expected.is_finite():
        raise ValueError("Invalid reference value")

    if actual is None or not actual.is_finite():

        status = "FAIL"
        reason = "Missing or invalid extracted value"

    elif row["actual_currency"] != row["currency"]:

        status = "FAIL"
        reason = "Currency mismatch"

    else:

        difference = actual - expected

        status = "PASS" if difference == 0 else "FAIL"

        reason = (
            "Exact match"
            if status == "PASS"
            else "Financial value mismatch"
        )

    results.append({
        "ticker": row["ticker"],
        "fiscal_year": row["fiscal_year"],
        "metric": row["metric"],
        "expected_value": expected,
        "actual_value": actual,
        "difference": difference,
        "currency": row["currency"],
        "source_section": row["source_section"],
        "status": status,
        "reason": reason,
    })

    print(
        f"[{status}] "
        f"{row['ticker']:5} | "
        f"FY{row['fiscal_year']} | "
        f"{row['metric']:22} | "
        f"Difference: {difference}"
    )


# 8. Generate reconciliation report

report_df = pd.DataFrame(results)

report_df.to_csv(
    STAGING_DIR / "financial_reconciliation_report.csv",
    index=False,
)


# 9. Generate summary

total_checks = len(report_df)

passed_checks = int(
    report_df["status"].eq("PASS").sum()
)

failed_checks = total_checks - passed_checks

match_rate = passed_checks / total_checks * 100

coverage = total_checks / len(financial_long) * 100

print("\n" + "=" * 70)
print("RECONCILIATION SUMMARY")
print("=" * 70)

print(f"Total reference checks: {total_checks}")
print(f"Passed checks: {passed_checks}")
print(f"Failed checks: {failed_checks}")
print(f"Sample match rate: {match_rate:.2f}%")
print(f"Dataset coverage: {coverage:.2f}%")

print("\nReport: financial_reconciliation_report.csv")

if failed_checks:
    raise SystemExit(1)

print("\nFinancial reconciliation completed successfully.")
