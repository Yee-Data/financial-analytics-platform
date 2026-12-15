from statistics import median

from sqlalchemy import text

from rag.database import get_reader_engine


RUNS = 7
WARMUP_RUNS = 2


VECTOR_QUERY = """
SELECT
    chunk_id,
    embedding OPERATOR(extensions.<=>)
        CAST(:query_vector AS extensions.vector(384))
        AS distance
FROM rag.chunks
ORDER BY distance
LIMIT 10
"""


KEYWORD_QUERY = """
SELECT
    chunk_id,
    ts_rank_cd(
        search_vector,
        websearch_to_tsquery('english', 'cybersecurity risk')
    ) AS relevance
FROM rag.chunks
WHERE search_vector @@ websearch_to_tsquery(
    'english', 'cybersecurity risk'
)
ORDER BY relevance DESC
LIMIT 10
"""


def configure_scan(connection, indexed):

    setting = "on" if indexed else "off"

    connection.execute(
        text(f"SET LOCAL enable_indexscan = {setting}")
    )

    connection.execute(
        text(f"SET LOCAL enable_bitmapscan = {setting}")
    )

    connection.execute(
        text(f"SET LOCAL enable_indexonlyscan = {setting}")
    )

    connection.execute(
        text("SET LOCAL enable_seqscan = on")
    )


def measure(connection, query, parameters, indexed):

    configure_scan(connection, indexed)

    result = connection.execute(
        text(
            "EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) "
            + query
        ),
        parameters,
    ).scalar_one()

    plan = result[0]

    return {
        "execution_ms": plan["Execution Time"],
        "buffers": plan["Plan"].get(
            "Shared Hit Blocks", 0
        ),
        "plan": plan["Plan"],
    }


def find_indexes(plan):

    indexes = []

    if "Index Name" in plan:
        indexes.append(plan["Index Name"])

    for child in plan.get("Plans", []):
        indexes.extend(find_indexes(child))

    return indexes


def benchmark(connection, name, query, parameters):

    results = {
        "sequential": [],
        "indexed": [],
    }

    for run in range(WARMUP_RUNS + RUNS):

        # Alternate execution order to reduce timing bias.
        modes = (
            [False, True]
            if run % 2 == 0
            else [True, False]
        )

        for indexed in modes:

            result = measure(
                connection,
                query,
                parameters,
                indexed,
            )

            if run >= WARMUP_RUNS:

                mode = (
                    "indexed"
                    if indexed
                    else "sequential"
                )

                results[mode].append(result)

    print(f"\n{name}")
    print("-" * 55)

    medians = {}

    for mode, measurements in results.items():

        times = [
            item["execution_ms"]
            for item in measurements
        ]

        buffers = [
            item["buffers"]
            for item in measurements
        ]

        medians[mode] = median(times)

        print(f"\nMode: {mode}")
        print(f"Runs: {len(times)}")
        print(f"Median: {median(times):.3f} ms")
        print(f"Minimum: {min(times):.3f} ms")
        print(f"Maximum: {max(times):.3f} ms")
        print(f"Median buffer hits: {median(buffers)}")

        indexes = sorted({
            index
            for item in measurements
            for index in find_indexes(item["plan"])
        })

        print(f"Indexes used: {indexes}")

    speedup = (
        medians["sequential"]
        / medians["indexed"]
    )

    print(f"\nSpeedup ratio: {speedup:.3f}x")


def main():

    engine = get_reader_engine()

    try:

        with engine.begin() as connection:

            query_vector = connection.execute(
                text("""
                    SELECT CAST(embedding AS TEXT)
                    FROM rag.chunks
                    ORDER BY chunk_id
                    LIMIT 1
                """)
            ).scalar_one()

            benchmark(
                connection,
                "VECTOR SEARCH BENCHMARK",
                VECTOR_QUERY,
                {"query_vector": query_vector},
            )

            benchmark(
                connection,
                "KEYWORD SEARCH BENCHMARK",
                KEYWORD_QUERY,
                {},
            )

        print("\nRETRIEVAL BENCHMARK COMPLETE")

    finally:

        engine.dispose()


if __name__ == "__main__":
    main()