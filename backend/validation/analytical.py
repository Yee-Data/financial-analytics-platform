
import csv

from sqlalchemy import text

from database.connection import engine
from loading.reader import STAGING_DIR


VIEWS = (
    "vw_financial_base",
    "vw_financial_kpis",
    "vw_company_rankings",
    "vw_financial_risk_monitoring",
)


def check(connection, results, rule, description,
          query, expected=0):

    actual = connection.execute(
        text(query)
    ).scalar_one()

    status = "PASS" if actual == expected else "FAIL"

    results.append({
        "rule_id": rule,
        "description": description,
        "expected": expected,
        "actual": actual,
        "status": status,
    })

    print(f"{rule} | {status} | {description}")


def validate_views(connection, results):

    for index, view in enumerate(VIEWS, start=1):

        check(
            connection, results,
            f"AV{index:02d}A",
            f"{view}: record count",
            f"""
            SELECT COUNT(*)
            FROM analytics.{view}
            """,
            expected=25,
        )

        check(
            connection, results,
            f"AV{index:02d}B",
            f"{view}: duplicate company-year records",
            f"""
            SELECT COUNT(*)
            FROM (
                SELECT ticker, fiscal_year
                FROM analytics.{view}
                GROUP BY ticker, fiscal_year
                HAVING COUNT(*) > 1
            ) AS duplicates
            """,
        )


def validate_kpis(connection, results):

    checks = [
        (
            "AV05",
            "Free cash flow calculation",
            """
            SELECT COUNT(*)
            FROM analytics.vw_financial_base
            WHERE free_cash_flow IS DISTINCT FROM
                operating_cash_flow - capital_expenditure
            """,
        ),
        (
            "AV06",
            "Operating margin calculation",
            """
            SELECT COUNT(*)
            FROM analytics.vw_financial_kpis
            WHERE operating_margin_pct IS DISTINCT FROM
                operating_income / NULLIF(revenue, 0) * 100
            """,
        ),
        (
            "AV07",
            "Net profit margin calculation",
            """
            SELECT COUNT(*)
            FROM analytics.vw_financial_kpis
            WHERE net_profit_margin_pct IS DISTINCT FROM
                net_income / NULLIF(revenue, 0) * 100
            """,
        ),
        (
            "AV08",
            "Free cash flow margin calculation",
            """
            SELECT COUNT(*)
            FROM analytics.vw_financial_kpis
            WHERE fcf_margin_pct IS DISTINCT FROM
                free_cash_flow / NULLIF(revenue, 0) * 100
            """,
        ),
        (
            "AV09",
            "Capital expenditure intensity",
            """
            SELECT COUNT(*)
            FROM analytics.vw_financial_kpis
            WHERE capex_intensity_pct IS DISTINCT FROM
                capital_expenditure
                / NULLIF(revenue, 0) * 100
            """,
        ),
        (
            "AV10",
            "FY2021 historical growth is unavailable",
            """
            SELECT COUNT(*)
            FROM analytics.vw_financial_kpis
            WHERE fiscal_year = 2021
            AND (
                revenue_growth_pct IS NOT NULL
                OR operating_income_growth_pct IS NOT NULL
                OR net_income_growth_pct IS NOT NULL
            )
            """,
        ),
        (
            "AV11",
            "Revenue growth reconciliation",
            """
            SELECT COUNT(*)
            FROM analytics.vw_financial_kpis AS current
            JOIN analytics.vw_financial_base AS previous
                ON current.company_id = previous.company_id
                AND current.fiscal_year =
                    previous.fiscal_year + 1
            WHERE current.revenue_growth_pct
                IS DISTINCT FROM
                (current.revenue - previous.revenue)
                / NULLIF(previous.revenue, 0) * 100
            """,
        ),
    ]

    for rule, description, query in checks:
        check(
            connection, results,
            rule, description, query,
        )


def validate_rankings(connection, results):

    check(
        connection, results,
        "AV12",
        "Revenue ranking correctness",
        """
        SELECT COUNT(*)
        FROM analytics.vw_company_rankings AS r
        WHERE r.revenue_rank IS DISTINCT FROM (
            SELECT COUNT(DISTINCT b.revenue) + 1
            FROM analytics.vw_financial_base AS b
            WHERE b.fiscal_year = r.fiscal_year
            AND b.revenue > r.revenue
        )
        """,
    )

    check(
        connection, results,
        "AV13",
        "FY2021 growth rankings are unavailable",
        """
        SELECT COUNT(*)
        FROM analytics.vw_company_rankings
        WHERE fiscal_year = 2021
        AND revenue_growth_rank IS NOT NULL
        """,
    )


def validate_risk(connection, results):

    checks = [
        (
            "AV14",
            "Negative free cash flow flag",
            """
            SELECT COUNT(*)
            FROM analytics.vw_financial_risk_monitoring
            WHERE negative_fcf_flag IS DISTINCT FROM
                CASE
                    WHEN free_cash_flow < 0 THEN 1
                    ELSE 0
                END
            """,
        ),
        (
            "AV15",
            "Exceptional revenue growth flag",
            """
            SELECT COUNT(*)
            FROM analytics.vw_financial_risk_monitoring
            WHERE exceptional_growth_flag IS DISTINCT FROM
                CASE
                    WHEN revenue_growth_pct IS NULL
                        THEN NULL
                    WHEN revenue_growth_pct > 100
                        THEN 1
                    ELSE 0
                END
            """,
        ),
        (
            "AV16",
            "Risk flag count consistency",
            """
            SELECT COUNT(*)
            FROM analytics.vw_financial_risk_monitoring
            WHERE risk_flag_count IS DISTINCT FROM (
                COALESCE(revenue_contraction_flag, 0)
                + COALESCE(
                    operating_income_contraction_flag, 0
                )
                + COALESCE(margin_deterioration_flag, 0)
                + negative_fcf_flag
                + high_capex_flag
                + COALESCE(weak_cash_conversion_flag, 0)
                + net_loss_flag
            )
            """,
        ),
        (
            "AV17",
            "Risk classification consistency",
            """
            SELECT COUNT(*)
            FROM analytics.vw_financial_risk_monitoring
            WHERE risk_level IS DISTINCT FROM
                CASE
                    WHEN risk_flag_count >= 3
                        THEN 'HIGH'
                    WHEN risk_flag_count >= 1
                        THEN 'MODERATE'
                    WHEN evaluated_risk_rules < 7
                        THEN 'INSUFFICIENT DATA'
                    ELSE 'LOW'
                END
            """,
        ),
    ]

    for rule, description, query in checks:
        check(
            connection, results,
            rule, description, query,
        )


def validate_permissions(connection, results):

    for index, view in enumerate(VIEWS, start=1):

        for role in ("anon", "authenticated"):

            check(
                connection, results,
                f"SEC{index:02d}_{role}",
                f"{role}: no SELECT access to {view}",
                f"""
                SELECT has_table_privilege(
                    '{role}',
                    'analytics.{view}',
                    'SELECT'
                )
                """,
                expected=False,
            )


def export_report(results):

    path = (
        STAGING_DIR
        / "analytical_validation_report.csv"
    )

    with path.open(
        "w",
        encoding="utf-8",
        newline="",
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=[
                "rule_id",
                "description",
                "expected",
                "actual",
                "status",
            ],
        )

        writer.writeheader()
        writer.writerows(results)

    return path


def main():

    results = []

    print("=" * 60)
    print("ANALYTICAL VIEW VALIDATION")
    print("=" * 60)

    with engine.connect() as connection:

        connection = connection.execution_options(
            isolation_level="REPEATABLE READ"
        )

        with connection.begin():

            connection.execute(
                text("SET TRANSACTION READ ONLY")
            )

            validate_views(connection, results)
            validate_kpis(connection, results)
            validate_rankings(connection, results)
            validate_risk(connection, results)
            validate_permissions(connection, results)

    path = export_report(results)

    passed = sum(
        row["status"] == "PASS"
        for row in results
    )

    failed = len(results) - passed

    print("=" * 60)
    print("VALIDATION SUMMARY")
    print("=" * 60)

    print(f"Views validated: {len(VIEWS)}")
    print(f"Total checks: {len(results)}")
    print(f"Passed: {passed}")
    print(f"Failed: {failed}")
    print(f"Report: {path}")

    if failed:
        print("Analytical validation: FAILED")
        raise SystemExit(1)

    print("Analytical validation: PASSED")


if __name__ == "__main__":
    try:
        main()
    finally:
        engine.dispose()
