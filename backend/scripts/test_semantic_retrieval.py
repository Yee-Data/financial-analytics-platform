from rag.retrieval.models import (
    RetrievalRequest,
    RetrievalFilters,
)

from rag.retrieval.semantic import semantic_search


def main():

    cases = [
        (
            "SR01",
            RetrievalRequest(
                query="What risks affect semiconductor manufacturing?",
                top_k=5,
            ),
            5,
        ),
        (
            "SR02",
            RetrievalRequest(
                query="What cybersecurity risks does Microsoft face?",
                filters=RetrievalFilters(
                    ticker="MSFT",
                    fiscal_year=2025,
                    section="1A",
                ),
                top_k=5,
            ),
            5,
        ),
        (
            "SR03",
            RetrievalRequest(
                query="What market risks exist?",
                filters=RetrievalFilters(
                    ticker="GOOGL",
                    fiscal_year=2023,
                    section="7A",
                ),
                top_k=10,
            ),
            7,
        ),
        (
            "SR04",
            RetrievalRequest(
                query="What is Tesla's strategy?",
                filters=RetrievalFilters(
                    ticker="TSLA",
                ),
                top_k=5,
            ),
            0,
        ),
    ]

    for name, request, expected_count in cases:

        response = semantic_search(request)

        assert response.mode == "semantic"

        assert len(response.results) == expected_count

        ids = [
            row.chunk_id
            for row in response.results
        ]

        assert len(ids) == len(set(ids))

        distances = [
            row.cosine_distance
            for row in response.results
        ]

        assert distances == sorted(distances)

        for rank, row in enumerate(
            response.results,
            start=1,
        ):

            assert row.semantic_rank == rank

            assert -1e-6 <= row.cosine_distance <= 2.000001

            assert row.content.strip()

            assert row.source_url.startswith(
                "https://www.sec.gov/"
            )

            for field in (
                "ticker",
                "fiscal_year",
                "section",
            ):

                expected = getattr(
                    request.filters,
                    field,
                )

                if expected is not None:

                    assert getattr(
                        row,
                        field,
                    ) == expected

        print(
            f"{name} | "
            f"Results: {len(response.results)} | "
            f"{response.execution_ms:.2f} ms | PASS"
        )

    print("\n" + "=" * 65)
    print("SEMANTIC RETRIEVAL SUMMARY")
    print("Test cases: 4")
    print("Passed: 4")
    print("Failed: 0")
    print("Metadata leakage: 0")
    print("\nALL SEMANTIC RETRIEVAL CHECKS PASSED")


if __name__ == "__main__":
    main()