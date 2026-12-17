from rag.config import RRF_K

from rag.retrieval.models import (
    RetrievalRequest,
    RetrievalFilters,
)

from rag.retrieval.service import hybrid_search

from rag.retrieval.query import (
    prepare_keyword_query,
)


def validate_response(response, request):

    assert response.mode == "hybrid"

    assert response.query == request.query

    assert response.filters == request.filters

    assert len(response.results) <= request.top_k

    ids = [
        row.chunk_id
        for row in response.results
    ]

    assert len(ids) == len(set(ids))

    scores = [
        row.rrf_score
        for row in response.results
    ]

    assert scores == sorted(
        scores,
        reverse=True,
    )

    for row in response.results:

        assert row.rrf_score > 0

        assert (
            row.semantic_rank is not None
            or row.keyword_rank is not None
        )

        expected_score = 0.0

        if row.semantic_rank is not None:

            expected_score += (
                1 / (RRF_K + row.semantic_rank)
            )

        if row.keyword_rank is not None:

            expected_score += (
                1 / (RRF_K + row.keyword_rank)
            )

        assert abs(
            row.rrf_score - expected_score
        ) < 1e-12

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


def display_response(response):

    print(f"Question: {response.query}")

    print(
        "Keyword query: "
        + prepare_keyword_query(
            response.query,
            response.filters,
        )
    )

    print(f"Results: {len(response.results)}")

    print(
        f"Execution: "
        f"{response.execution_ms:.2f} ms"
    )

    for rank, row in enumerate(
        response.results,
        start=1,
    ):

        print(
            f"\nRank {rank} | "
            f"{row.ticker} | "
            f"FY{row.fiscal_year} | "
            f"Item {row.section}"
        )

        print(
            f"Semantic rank: {row.semantic_rank} | "
            f"Keyword rank: {row.keyword_rank} | "
            f"RRF: {row.rrf_score:.6f}"
        )

        print(f"Content: {row.content[:180]}...")

        print(f"Source: {row.source_url}")


def main():

    cases = [
        (
            "HR01 - Unfiltered hybrid search",
            RetrievalRequest(
                query="What are the major cybersecurity risks?",
                top_k=5,
            ),
            5,
        ),
        (
            "HR02 - Combined metadata filters",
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
            "HR03 - Financial terminology",
            RetrievalRequest(
                query="What export controls affect NVIDIA?",
                filters=RetrievalFilters(
                    ticker="NVDA",
                    fiscal_year=2025,
                ),
                top_k=5,
            ),
            5,
        ),
        (
            "HR04 - Small candidate pool",
            RetrievalRequest(
                query="What foreign exchange risks exist?",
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
            "HR05 - Unsupported company",
            RetrievalRequest(
                query="What is Tesla's business strategy?",
                filters=RetrievalFilters(
                    ticker="TSLA",
                ),
                top_k=5,
            ),
            0,
        ),
        (
            "HR06 - Unsupported year",
            RetrievalRequest(
                query="What was Microsoft's revenue strategy?",
                filters=RetrievalFilters(
                    ticker="MSFT",
                    fiscal_year=2010,
                ),
                top_k=5,
            ),
            0,
        ),
        (
            "HR07 - Semantic-only fallback",
            RetrievalRequest(
                query="What is the",
                filters=RetrievalFilters(
                    ticker="AAPL",
                    fiscal_year=2025,
                ),
                top_k=5,
            ),
            5,
        ),
    ]

    passed = 0
    total_results = 0
    dual_method_results = 0

    for name, request, expected_count in cases:

        print("\n" + "=" * 65)
        print(name)

        response = hybrid_search(request)

        validate_response(response, request)

        assert len(
            response.results
        ) == expected_count

        if name.startswith("HR07"):

            assert all(
                row.keyword_rank is None
                for row in response.results
            )

        total_results += len(response.results)

        dual_method_results += sum(
            row.semantic_rank is not None
            and row.keyword_rank is not None
            for row in response.results
        )

        display_response(response)

        passed += 1

        print(f"\n{name}: PASS")

    print("\n" + "=" * 65)
    print("HYBRID RETRIEVAL SUMMARY")
    print(f"Test cases: {len(cases)}")
    print(f"Passed: {passed}")
    print(f"Failed: {len(cases) - passed}")
    print("Metadata leakage: 0")
    print("Duplicate chunk IDs: 0")
    print(f"Total passages: {total_results}")
    print(f"Dual-method passages: {dual_method_results}")

    print("\nALL HYBRID RETRIEVAL CHECKS PASSED")


if __name__ == "__main__":
    main()