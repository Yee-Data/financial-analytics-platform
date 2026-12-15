import json
import csv

from pathlib import Path

from sqlalchemy import text

from rag.database import get_reader_engine
from rag.embeddings.encoder import encode_query
from rag.config import VECTOR_TOP_K


PROJECT_ROOT = Path(__file__).resolve().parents[2]

REPORT_PATH = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "filtered_retrieval_report.csv"
)


TEST_CASES = [
    {
        "id": "FR01",
        "question": "What drives Apple's services growth?",
        "ticker": "AAPL",
        "fiscal_year": None,
        "section": None,
    },
    {
        "id": "FR02",
        "question": "What drove revenue growth?",
        "ticker": None,
        "fiscal_year": 2025,
        "section": None,
    },
    {
        "id": "FR03",
        "question": "What cybersecurity risks exist?",
        "ticker": None,
        "fiscal_year": None,
        "section": "1A",
    },
    {
        "id": "FR04",
        "question": "What cybersecurity risks does Microsoft face?",
        "ticker": "MSFT",
        "fiscal_year": 2025,
        "section": "1A",
    },
    {
        "id": "FR05",
        "question": "What drives NVIDIA's revenue growth?",
        "ticker": "NVDA",
        "fiscal_year": 2025,
        "section": "7",
    },
    {
        "id": "FR06",
        "question": "What are Amazon's business activities?",
        "ticker": "AMZN",
        "fiscal_year": 2024,
        "section": "1",
    },
    {
        "id": "FR07",
        "question": "What market risks affect Alphabet?",
        "ticker": "GOOGL",
        "fiscal_year": 2023,
        "section": "7A",
    },
    {
        "id": "FR08",
        "question": "What affects Apple's profitability?",
        "ticker": "AAPL",
        "fiscal_year": 2021,
        "section": "7",
    },
    {
        "id": "FR09",
        "question": "What risks does Microsoft face?",
        "ticker": "MSFT",
        "fiscal_year": 2010,
        "section": "1A",
    },
    {
        "id": "FR10",
        "question": "What is Tesla's business strategy?",
        "ticker": "TSLA",
        "fiscal_year": 2025,
        "section": "1",
    },
]


FROM_CLAUSE = """
FROM rag.chunks AS c
JOIN rag.documents AS d
    ON c.document_id = d.document_id
JOIN analytics.dim_filing AS f
    ON d.filing_id = f.filing_id
JOIN analytics.dim_company AS co
    ON f.company_id = co.company_id
"""


def build_filters(case):

    conditions = []
    parameters = {}

    fields = {
        "ticker": "co.ticker",
        "fiscal_year": "f.fiscal_year",
        "section": "d.section",
    }

    for key, column in fields.items():

        value = case[key]

        if value is not None:

            conditions.append(
                f"{column} = :{key}"
            )

            parameters[key] = value

    where_clause = (
        "WHERE " + " AND ".join(conditions)
        if conditions
        else ""
    )

    return where_clause, parameters


def evaluate_case(connection, case):

    where_clause, parameters = build_filters(case)

    candidate_count = connection.execute(
        text(
            "SELECT COUNT(*) "
            + FROM_CLAUSE
            + where_clause
        ),
        parameters,
    ).scalar_one()

    embedding = encode_query(case["question"])

    parameters["query_vector"] = json.dumps(
        embedding.reshape(-1).tolist(),
        separators=(",", ":"),
        allow_nan=False,
    )

    parameters["top_k"] = VECTOR_TOP_K

    # Materialize the filtered candidate set first.
    # Rank every eligible vector using exact distance.

    query = f"""
    WITH candidates AS MATERIALIZED (
        SELECT
            c.chunk_id,
            c.content,
            c.embedding,
            co.ticker,
            f.fiscal_year,
            d.section,
            f.source_url
        {FROM_CLAUSE}
        {where_clause}
    )
    SELECT
        CAST(chunk_id AS TEXT) AS chunk_id,
        ticker,
        fiscal_year,
        section,
        source_url,
        content,
        embedding OPERATOR(extensions.<=>)
            CAST(:query_vector AS extensions.vector(384))
            AS distance
    FROM candidates
    ORDER BY distance, chunk_id
    LIMIT :top_k
    """

    rows = connection.execute(
        text(query),
        parameters,
    ).mappings().all()

    expected_count = min(
        VECTOR_TOP_K,
        candidate_count,
    )

    assert len(rows) == expected_count, (
        f"{case['id']}: Incorrect result count."
    )

    if case["id"] in ("FR09", "FR10"):

        assert candidate_count == 0

    else:

        assert candidate_count > 0

    distances = []

    for row in rows:

        for field in (
            "ticker",
            "fiscal_year",
            "section",
        ):

            if case[field] is not None:

                assert row[field] == case[field], (
                    f"{case['id']}: "
                    f"Metadata leakage in {field}"
                )

        assert row["source_url"].startswith(
            "https://www.sec.gov/"
        )

        assert row["content"].strip()

        distances.append(row["distance"])

    assert distances == sorted(distances)

    plan = connection.execute(
        text(
            "EXPLAIN (ANALYZE, FORMAT JSON) "
            + query
        ),
        parameters,
    ).scalar_one()[0]

    elapsed = plan["Execution Time"]

    print(
        f"{case['id']} | "
        f"Candidates: {candidate_count:4d} | "
        f"Returned: {len(rows):2d} | "
        f"{elapsed:.3f} ms | PASS"
    )

    return {
        "test_id": case["id"],
        "question": case["question"],
        "ticker": case["ticker"],
        "fiscal_year": case["fiscal_year"],
        "section": case["section"],
        "candidate_count": candidate_count,
        "expected_results": expected_count,
        "actual_results": len(rows),
        "execution_ms": elapsed,
        "metadata_leakage": 0,
        "status": "PASS",
    }


def main():

    engine = get_reader_engine()

    results = []

    print("=" * 65)
    print("METADATA-FILTERED RETRIEVAL VALIDATION")
    print("=" * 65)

    try:

        with engine.begin() as connection:

            connection.execute(
                text(
                    "SET TRANSACTION ISOLATION LEVEL "
                    "REPEATABLE READ, READ ONLY"
                )
            )

            for case in TEST_CASES:

                result = evaluate_case(
                    connection,
                    case,
                )

                results.append(result)

        REPORT_PATH.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

        with REPORT_PATH.open(
            "w",
            newline="",
            encoding="utf-8",
        ) as file:

            writer = csv.DictWriter(
                file,
                fieldnames=list(results[0]),
            )

            writer.writeheader()
            writer.writerows(results)

        print("\n" + "=" * 65)
        print("VALIDATION SUMMARY")
        print("=" * 65)

        print(f"Test cases: {len(results)}")

        print(
            "Passed:",
            sum(
                row["status"] == "PASS"
                for row in results
            ),
        )

        print("Metadata leakage: 0")

        print(
            "Empty-result cases:",
            sum(
                row["actual_results"] == 0
                for row in results
            ),
        )

        print(f"Report: {REPORT_PATH}")

        print(
            "\nALL FILTERED RETRIEVAL "
            "CHECKS PASSED"
        )

    finally:

        engine.dispose()


if __name__ == "__main__":
    main()