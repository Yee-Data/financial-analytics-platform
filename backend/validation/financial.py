
from pathlib import Path
from decimal import Decimal
from datetime import date
import pandas as pd


# 1. Configure paths

PROJECT_ROOT = Path(__file__).resolve().parents[2]
STAGING_DIR = PROJECT_ROOT / "data" / "staging"


# 2. Load financial data

df = pd.read_csv(
    STAGING_DIR / "financial_performance.csv",
    dtype=str,
)

df = df.sort_values(["ticker", "fiscal_year"])

results = []


# 3. Create reusable validation function

def validate(row, rule_id, rule_name, condition,
             severity, observed_value):

    status = "PASS" if condition else severity

    results.append({
        "ticker": row["ticker"],
        "fiscal_year": row["fiscal_year"],
        "rule_id": rule_id,
        "rule_name": rule_name,
        "severity": severity,
        "observed_value": observed_value,
        "status": status,
    })


# 4. Validate individual financial records

previous_records = {}

for _, row in df.iterrows():

    ticker = row["ticker"]
    fiscal_year = int(row["fiscal_year"])

    revenue = Decimal(row["revenue"])
    operating_income = Decimal(row["operating_income"])
    net_income = Decimal(row["net_income"])
    ocf = Decimal(row["operating_cash_flow"])
    capex = Decimal(row["capital_expenditure"])

    period_start = date.fromisoformat(row["period_start"])
    period_end = date.fromisoformat(row["period_end"])
    filing_date = date.fromisoformat(row["filing_date"])

    duration = (period_end - period_start).days + 1

    free_cash_flow = ocf - capex

    # Hard failure rules

    validate(
        row, "FQ01", "Positive revenue",
        revenue > 0, "FAIL", revenue
    )

    validate(
        row, "FQ02", "Non-negative CapEx",
        capex >= 0, "FAIL", capex
    )

    validate(
        row, "FQ03", "Valid fiscal period duration",
        350 <= duration <= 380, "FAIL", duration
    )

    validate(
        row, "FQ04", "Valid filing chronology",
        filing_date > period_end, "FAIL", filing_date
    )

    # Financial margin warnings

    if revenue > 0:

        operating_margin = operating_income / revenue * 100
        net_margin = net_income / revenue * 100

        validate(
            row, "FQ05", "Operating margin range",
            -100 <= operating_margin <= 100,
            "WARNING", round(operating_margin, 2)
        )

        validate(
            row, "FQ06", "Net margin range",
            -100 <= net_margin <= 100,
            "WARNING", round(net_margin, 2)
        )

    # Cash flow warnings

    validate(
        row, "FQ07", "Non-negative free cash flow",
        free_cash_flow >= 0,
        "WARNING", free_cash_flow
    )

    validate(
        row, "FQ08", "CapEx within operating cash flow",
        capex <= ocf,
        "WARNING", capex - ocf
    )

    # Year-over-year anomaly detection

    previous = previous_records.get(ticker)

    if previous and previous["year"] == fiscal_year - 1:

        if previous["revenue"] != 0:

            revenue_growth = (
                (revenue - previous["revenue"])
                / abs(previous["revenue"])
            ) * 100

            validate(
                row, "FQ09", "Revenue growth anomaly",
                abs(revenue_growth) <= 100,
                "WARNING", round(revenue_growth, 2)
            )

        if previous["operating_income"] != 0:

            operating_growth = (
                (operating_income - previous["operating_income"])
                / abs(previous["operating_income"])
            ) * 100

            validate(
                row, "FQ10", "Operating income growth anomaly",
                abs(operating_growth) <= 100,
                "WARNING", round(operating_growth, 2)
            )

    previous_records[ticker] = {
        "year": fiscal_year,
        "revenue": revenue,
        "operating_income": operating_income,
    }


# 5. Generate quality report

report_df = pd.DataFrame(results)

report_df.to_csv(
    STAGING_DIR / "financial_quality_report.csv",
    index=False,
)


# 6. Calculate validation statistics

total_checks = len(report_df)

passed = int(report_df["status"].eq("PASS").sum())
warnings = int(report_df["status"].eq("WARNING").sum())
failures = int(report_df["status"].eq("FAIL").sum())


# 7. Display exceptions

print("\nFINANCIAL QUALITY VALIDATION")
print("=" * 65)

exceptions = report_df[
    report_df["status"] != "PASS"
]

if exceptions.empty:

    print("No financial quality exceptions detected.")

else:

    print(
        exceptions[
            [
                "ticker",
                "fiscal_year",
                "rule_id",
                "rule_name",
                "observed_value",
                "status",
            ]
        ].to_string(index=False)
    )


# 8. Display summary

print("\n" + "=" * 65)
print("FINANCIAL QUALITY SUMMARY")
print("=" * 65)

print(f"Financial records: {len(df)}")
print(f"Total quality checks: {total_checks}")
print(f"Passed checks: {passed}")
print(f"Warnings: {warnings}")
print(f"Hard failures: {failures}")

print("\nReport: financial_quality_report.csv")

if failures:
    print("Data quality gate: FAILED")
    raise SystemExit(1)

print("Data quality gate: PASSED")
