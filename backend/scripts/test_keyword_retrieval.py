from rag.retrieval.models import (
    RetrievalRequest,
    RetrievalFilters,
)

from rag.retrieval.keyword import (
    keyword_search,
)


def validate_response(response, request):

    assert response.mode == "keyword"

    assert len(response.results) <= request.top_k

    ids = [
        result.chunk_id
        for result in response.results
    ]

    assert len(ids) == len(set(ids))

    scores = [
        result.keyword_score
        for result in response.results
    ]

    assert scores == sorted(
        scores,
        reverse=True,
    )

    for rank, result in enumerate(
        response.results,
        start=1,
    ):

        assert result.keyword_rank == rank

        assert result.keyword_score >= 0

        assert result.semantic_rank is None

        assert result.cosine_distance is None

        assert result.content.strip()

        assert result.source_url.startswith(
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
                    result,
                    field,
                ) == expected


def display_response(response):

    print(f"Query: {response.query}")

    print(
        f"Filters: "
        f"{response.filters.model_dump()}"
    )

    print(
        f"Results: {len(response.results)}"
    )

    print(
        f"Execution: "
        f"{response.execution_ms:.2f} ms"
    )

    for result in response.results[:3]:

        print(
            f"Rank {result.keyword_rank} | "
            f"{result.ticker} | "
            f"FY{result.fiscal_year} | "
            f"Item {result.section} | "
            f"Score: {result.keyword_score:.6f}"
        )

        print(
            f"Content: "
            f"{result.content[:200]}..."
        )

        print(f"Source: {result.source_url}")


def main():

    cases = [
        (
            "KR01 - Unfiltered keyword search",
            RetrievalRequest(
                query="cybersecurity risk",
                top_k=5,
            ),
            True,
        ),
        (
            "KR02 - Company filter",
            RetrievalRequest(
                query="export controls",
                filters=RetrievalFilters(
                    ticker="NVDA",
                ),
                top_k=5,
            ),
            True,
        ),
        (
            "KR03 - Combined metadata filters",
            RetrievalRequest(
                query="cybersecurity",
                filters=RetrievalFilters(
                    ticker="MSFT",
                    fiscal_year=2025,
                    section="1A",
                ),
                top_k=5,
            ),
            True,
        ),
        (
            "KR04 - Phrase search",
            RetrievalRequest(
                query='"artificial intelligence"',
                top_k=5,
            ),
            True,
        ),
        (
            "KR05 - Boolean OR search",
            RetrievalRequest(
                query="cybersecurity OR ransomware",
                top_k=5,
            ),
            True,
        ),
        (
            "KR06 - No matching terminology",
            RetrievalRequest(
                query="xyznonexistentfinancialterm",
                top_k=5,
            ),
            False,
        ),
        (
            "KR07 - Unsupported company",
            RetrievalRequest(
                query="revenue",
                filters=RetrievalFilters(
                    ticker="TSLA",
                ),
                top_k=5,
            ),
            False,
        ),
        (
            "KR08 - Unsupported fiscal year",
            RetrievalRequest(
                query="revenue",
                filters=RetrievalFilters(
                    fiscal_year=2010,
                ),
                top_k=5,
            ),
            False,
        ),
        (
            "KR09 - Stop-word-only query",
            RetrievalRequest(
                query="the and of",
                top_k=5,
            ),
            False,
        ),
    ]

    passed = 0

    for name, request, expect_results in cases:

        print("\n" + "=" * 65)

        print(name)

        response = keyword_search(request)

        validate_response(
            response,
            request,
        )

        if expect_results:

            assert len(response.results) > 0

        else:

            assert len(response.results) == 0

        display_response(response)

        passed += 1

        print(f"\n{name}: PASS")

    print("\n" + "=" * 65)

    print("KEYWORD RETRIEVAL SUMMARY")

    print(f"Test cases: {len(cases)}")

    print(f"Passed: {passed}")

    print(f"Failed: {len(cases) - passed}")

    print("Metadata leakage: 0")

    print(
        "\nALL KEYWORD RETRIEVAL "
        "CHECKS PASSED"
    )


if __name__ == "__main__":
    main()