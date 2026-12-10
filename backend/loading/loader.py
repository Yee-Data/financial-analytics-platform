
from sqlalchemy import select, func
from sqlalchemy.dialects.postgresql import insert

from database.connection import engine

from database.models import (
    DimCompany,
    DimFiling,
    FactFinancialPerformance,
    ExtractionEvidence,
)

from loading.reader import METRICS


def upsert(
    connection,
    model,
    records,
    conflict_columns,
    update_columns,
):
    if not records:
        return

    table = model.__table__

    statement = insert(table).values(records)

    statement = statement.on_conflict_do_update(
        index_elements=conflict_columns,
        set_={
            column: statement.excluded[column]
            for column in update_columns
        },
    )

    connection.execute(statement)


def load_companies(connection, financial):
    companies = {}

    for row in sorted(
        financial,
        key=lambda item: item["fiscal_year"],
    ):
        companies[row["ticker"]] = {
            "ticker": row["ticker"],
            "company_name": row["company_name"],
            "cik": row["cik"],
        }

    upsert(
        connection,
        DimCompany,
        list(companies.values()),
        conflict_columns=["ticker"],
        update_columns=["company_name", "cik"],
    )

    result = connection.execute(
        select(
            DimCompany.ticker,
            DimCompany.company_id,
        )
    )

    return dict(result.all())


def load_filings(
    connection,
    financial,
    manifest,
    company_ids,
):
    records = []

    for row in financial:
        filing = manifest[row["accession_number"]]

        records.append({
            "company_id": company_ids[row["ticker"]],
            "fiscal_year": row["fiscal_year"],
            "form": filing["form"],
            "period_start": row["period_start"],
            "report_date": row["period_end"],
            "filing_date": row["filing_date"],
            "accession_number": row["accession_number"],
            "primary_document": filing["primary_document"],
            "source_url": filing["source_url"],
            "local_path": filing["local_path"],
        })

    upsert(
        connection,
        DimFiling,
        records,
        conflict_columns=["accession_number"],
        update_columns=[
            "company_id",
            "fiscal_year",
            "form",
            "period_start",
            "report_date",
            "filing_date",
            "primary_document",
            "source_url",
            "local_path",
        ],
    )

    result = connection.execute(
        select(
            DimFiling.accession_number,
            DimFiling.filing_id,
        )
    )

    return dict(result.all())


def load_financial_performance(
    connection,
    financial,
    filing_ids,
):
    records = []

    for row in financial:
        records.append({
            "filing_id": filing_ids[
                row["accession_number"]
            ],
            **{
                metric: row[metric]
                for metric in METRICS
            },
            "currency": row["currency"],
            "extracted_at": row["extracted_at"],
        })

    upsert(
        connection,
        FactFinancialPerformance,
        records,
        conflict_columns=["filing_id"],
        update_columns=[
            *METRICS,
            "currency",
            "extracted_at",
        ],
    )


def load_extraction_evidence(
    connection,
    evidence,
    filing_ids,
):
    records = []

    for row in evidence:
        records.append({
            "filing_id": filing_ids[
                row["accession_number"]
            ],
            "metric": row["metric"],
            "tag": row["tag"],
            "context_id": row["context_id"],
            "unit_ref": row["unit_ref"],
            "raw_value": row["raw_value"],
            "scale": row["scale"],
            "sign": row["sign"],
            "fact_id": row["fact_id"],
            "source_value": row["value"],
        })

    upsert(
        connection,
        ExtractionEvidence,
        records,
        conflict_columns=[
            "filing_id",
            "metric",
        ],
        update_columns=[
            "tag",
            "context_id",
            "unit_ref",
            "raw_value",
            "scale",
            "sign",
            "fact_id",
            "source_value",
        ],
    )


def verify_record_counts(connection):
    expected = {
        DimCompany: 5,
        DimFiling: 25,
        FactFinancialPerformance: 25,
        ExtractionEvidence: 125,
    }

    counts = {}

    for model, expected_count in expected.items():
        table = model.__table__

        actual_count = connection.execute(
            select(func.count()).select_from(table)
        ).scalar_one()

        if actual_count != expected_count:
            raise ValueError(
                f"{table.name}: expected "
                f"{expected_count}, got {actual_count}"
            )

        counts[table.name] = actual_count

    return counts


def load_warehouse(financial, evidence, manifest):
    with engine.begin() as connection:

        company_ids = load_companies(
            connection,
            financial,
        )

        filing_ids = load_filings(
            connection,
            financial,
            manifest,
            company_ids,
        )

        load_financial_performance(
            connection,
            financial,
            filing_ids,
        )

        load_extraction_evidence(
            connection,
            evidence,
            filing_ids,
        )

        counts = verify_record_counts(connection)

    return counts
