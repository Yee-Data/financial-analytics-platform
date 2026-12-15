import csv
import json

from pathlib import Path
from statistics import mean, median

from sqlalchemy import text

from rag.database import get_reader_engine
from rag.embeddings.encoder import encode_query
from rag.evaluation.recall_questions import QUESTIONS


PROJECT_ROOT = Path(__file__).resolve().parents[2]

REPORT_PATH = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "hnsw_recall_report.csv"
)

EF_VALUES = [40, 80, 120]

TOP_K = 10


SEARCH_QUERY = """
SELECT
    CAST(chunk_id AS TEXT) AS chunk_id,
    embedding OPERATOR(extensions.<=>)
        CAST(:query_vector AS extensions.vector(384))
        AS distance
FROM rag.chunks
ORDER BY distance
LIMIT :top_k
"""


def configure_search(connection, approximate, ef=40):

    setting = "on" if approximate else "off"

    for option in (
        "enable_indexscan",
        "enable_bitmapscan",
        "enable_indexonlyscan",
    ):

        connection.execute(
            text(f"SET LOCAL {option} = {setting}")
        )

    connection.execute(
        text("SET LOCAL enable_seqscan = on")
    )

    connection.execute(
        text(
            "SELECT set_config("
            "'hnsw.ef_search', :value, true)"
        ),
        {"value": str(ef)},
    )


def find_indexes(plan):

    indexes = []

    if "Index Name" in plan:
        indexes.append(plan["Index Name"])

    for child in plan.get("Plans", []):
        indexes.extend(find_indexes(child))

    return indexes


def retrieve(connection, vector, approximate, ef=40):

    configure_search(
        connection,
        approximate,
        ef,
    )

    parameters = {
        "query_vector": vector,
        "top_k": TOP_K,
    }

    rows = connection.execute(
        text(SEARCH_QUERY),
        parameters,
    ).mappings().all()

    plan = connection.execute(
        text(
            "EXPLAIN (ANALYZE, FORMAT JSON) "
            + SEARCH_QUERY
        ),
        parameters,
    ).scalar_one()[0]

    indexes = find_indexes(plan["Plan"])

    if approximate:

        assert (
            "idx_chunks_embedding_hnsw" in indexes
        ), "HNSW index was not used."

    else:

        assert (
            "idx_chunks_embedding_hnsw" not in indexes
        ), "Exact search unexpectedly used HNSW."

    ids = [
        row["chunk_id"]
        for row in rows
    ]

    assert len(ids) == TOP_K

    return ids, plan["Execution Time"]


def recall_at_k(exact, approximate, k):

    expected = set(exact[:k])

    retrieved = set(approximate[:k])

    return len(
        expected.intersection(retrieved)
    ) / k


def save_report(records):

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
            fieldnames=list(records[0]),
        )

        writer.writeheader()
        writer.writerows(records)


def summarize(records):

    print("\n" + "=" * 65)
    print("HNSW RECALL EVALUATION SUMMARY")
    print("=" * 65)

    for ef in EF_VALUES:

        selected = [
            row for row in records
            if row["ef_search"] == ef
        ]

        recall_5 = [
            row["recall_at_5"]
            for row in selected
        ]

        recall_10 = [
            row["recall_at_10"]
            for row in selected
        ]

        latency = [
            row["hnsw_execution_ms"]
            for row in selected
        ]

        print(f"\nef_search: {ef}")
        print(f"Questions: {len(selected)}")

        print(
            f"Mean Recall@5: "
            f"{mean(recall_5):.2%}"
        )

        print(
            f"Mean Recall@10: "
            f"{mean(recall_10):.2%}"
        )

        print(
            f"Worst Recall@10: "
            f"{min(recall_10):.2%}"
        )

        print(
            f"Median execution: "
            f"{median(latency):.3f} ms"
        )

        print(
            "Perfect Recall@10:",
            sum(value == 1.0 for value in recall_10),
            f"/ {len(selected)}",
        )


def main():

    engine = get_reader_engine()

    records = []

    try:

        for category, questions in QUESTIONS.items():

            for question in questions:

                print(f"\nQuestion: {question}")

                embedding = encode_query(question)

                vector = json.dumps(
                    embedding.reshape(-1).tolist(),
                    separators=(",", ":"),
                    allow_nan=False,
                )

                with engine.begin() as connection:

                    connection.execute(
                        text(
                            "SET TRANSACTION ISOLATION LEVEL "
                            "REPEATABLE READ, READ ONLY"
                        )
                    )

                    exact_ids, exact_ms = retrieve(
                        connection,
                        vector,
                        approximate=False,
                    )

                    for ef in EF_VALUES:

                        hnsw_ids, hnsw_ms = retrieve(
                            connection,
                            vector,
                            approximate=True,
                            ef=ef,
                        )

                        r5 = recall_at_k(
                            exact_ids,
                            hnsw_ids,
                            5,
                        )

                        r10 = recall_at_k(
                            exact_ids,
                            hnsw_ids,
                            10,
                        )

                        records.append({
                            "category": category,
                            "question": question,
                            "ef_search": ef,
                            "recall_at_5": r5,
                            "recall_at_10": r10,
                            "exact_execution_ms": exact_ms,
                            "hnsw_execution_ms": hnsw_ms,
                            "exact_ids": "|".join(exact_ids),
                            "hnsw_ids": "|".join(hnsw_ids),
                        })

                        print(
                            f"ef={ef:3d} | "
                            f"R@5={r5:.0%} | "
                            f"R@10={r10:.0%} | "
                            f"{hnsw_ms:.3f} ms"
                        )

        assert len(records) == 60

        save_report(records)

        summarize(records)

        print(f"\nReport: {REPORT_PATH}")

        print("\nHNSW RECALL EVALUATION COMPLETE")

    finally:

        engine.dispose()


if __name__ == "__main__":
    main()