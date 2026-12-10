
import csv

from sqlalchemy import text

from database.connection import engine
from loading.reader import (
    prepare_staging_data,
    STAGING_DIR,
    METRICS,
)


FINANCIAL_QUERY = """
SELECT
    c.ticker,
    c.cik,
    f.fiscal_year,
    f.accession_number,
    p.revenue,
    p.operating_income,
    p.net_income,
    p.operating_cash_flow,
    p.capital_expenditure,
    p.currency
FROM analytics.fact_financial_performance p
JOIN analytics.dim_filing f
    ON p.filing_id = f.filing_id
JOIN analytics.dim_company c
    ON f.company_id = c.company_id
"""


EVIDENCE_QUERY = """
SELECT
    f.accession_number,
    e.metric,
    e.tag,
    e.context_id,
    e.unit_ref,
    e.raw_value,
    e.scale,
    e.sign,
    e.fact_id,
    e.source_value
FROM analytics.extraction_evidence e
JOIN analytics.dim_filing f
    ON e.filing_id = f.filing_id
"""


def add_result(
    results,
    category,
    accession,
    field,
    expected,
    actual,
):
    results.append({
        "category": category,
        "accession_number": accession,
        "field": field,
        "expected_value": expected,
        "actual_value": actual,
        "status": (
            "PASS" if expected == actual else "FAIL"
        ),
    })


def reconcile_financial(
    financial,
    database_rows,
    results,
):
    lookup = {
        row["accession_number"]: row
        for row in database_rows
    }

    expected_keys = {
        row["accession_number"]
        for row in financial
    }

    add_result(
        results,
        "coverage",
        "ALL",
        "financial_record_count",
        len(financial),
        len(database_rows),
    )

    add_result(
        results,
        "coverage",
        "ALL",
        "financial_accession_coverage",
        sorted(expected_keys),
        sorted(lookup),
    )

    for row in financial:
        accession = row["accession_number"]
        actual = lookup.get(accession)

        if actual is None:
            add_result(
                results,
                "coverage",
                accession,
                "record_exists",
                True,
                False,
            )
            continue

        for field in (
            "ticker",
            "cik",
            "fiscal_year",
            "currency",
            *METRICS,
        ):
            add_result(
                results,
                "financial",
                accession,
                field,
                row[field],
                actual[field],
            )


def reconcile_evidence(
    evidence,
    database_rows,
    results,
):
    lookup = {
        (row["accession_number"], row["metric"]): row
        for row in database_rows
    }

    expected_keys = {
        (row["accession_number"], row["metric"])
        for row in evidence
    }

    add_result(
        results,
        "coverage",
        "ALL",
        "evidence_record_count",
        len(evidence),
        len(database_rows),
    )

    add_result(
        results,
        "coverage",
        "ALL",
        "evidence_key_coverage",
        sorted(expected_keys),
        sorted(lookup),
    )

    field_mapping = {
        "tag": "tag",
        "context_id": "context_id",
        "unit_ref": "unit_ref",
        "raw_value": "raw_value",
        "scale": "scale",
        "sign": "sign",
        "fact_id": "fact_id",
        "value": "source_value",
    }

    for row in evidence:
        accession = row["accession_number"]
        metric = row["metric"]

        actual = lookup.get((accession, metric))

        if actual is None:
            add_result(
                results,
                "coverage",
                accession,
                f"{metric}.exists",
                True,
                False,
            )
            continue

        for source_field, target_field in (
            field_mapping.items()
        ):
            add_result(
                results,
                "evidence",
                accession,
                f"{metric}.{target_field}",
                row[source_field],
                actual[target_field],
            )


def export_report(results):
    path = (
        STAGING_DIR
        / "warehouse_reconciliation_report.csv"
    )

    with path.open(
        "w",
        encoding="utf-8",
        newline="",
    ) as file:
        writer = csv.DictWriter(
            file,
            fieldnames=[
                "category",
                "accession_number",
                "field",
                "expected_value",
                "actual_value",
                "status",
            ],
        )

        writer.writeheader()
        writer.writerows(results)

    return path


def main():
    financial, evidence, manifest = (
        prepare_staging_data()
    )

    results = []

    with engine.connect() as connection:
        connection = connection.execution_options(
            isolation_level="REPEATABLE READ"
        )

        with connection.begin():
            database_financial = connection.execute(
                text(FINANCIAL_QUERY)
            ).mappings().all()

            database_evidence = connection.execute(
                text(EVIDENCE_QUERY)
            ).mappings().all()

    reconcile_financial(
        financial,
        database_financial,
        results,
    )

    reconcile_evidence(
        evidence,
        database_evidence,
        results,
    )

    report_path = export_report(results)

    passed = sum(
        row["status"] == "PASS"
        for row in results
    )

    failed = len(results) - passed

    print("=" * 55)
    print("WAREHOUSE RECONCILIATION REPORT")
    print("=" * 55)

    print(f"Financial records: {len(database_financial)}")
    print(f"Evidence records: {len(database_evidence)}")
    print(f"Total checks: {len(results)}")
    print(f"Passed: {passed}")
    print(f"Failed: {failed}")

    print(
        f"Reconciliation rate: "
        f"{passed / len(results) * 100:.2f}%"
    )

    print(f"Report: {report_path}")

    if failed:
        print("Warehouse reconciliation: FAILED")
        raise SystemExit(1)

    print("Warehouse reconciliation: PASSED")


if __name__ == "__main__":
    try:
        main()
    finally:
        engine.dispose()
