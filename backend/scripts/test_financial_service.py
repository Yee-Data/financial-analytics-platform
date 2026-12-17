from rag.retrieval.models import (
    RetrievalRequest,
    RetrievalFilters,
)

from rag.generation.service import (
    ask_financial_question,
)


def main():

    request = RetrievalRequest(
        query=(
            "What factors contributed to NVIDIA's "
            "Data Center revenue growth in FY2025?"
        ),
        filters=RetrievalFilters(
            ticker="NVDA",
            fiscal_year=2025,
        ),
        top_k=5,
    )

    print("=" * 70)
    print("FINANCIAL AI SERVICE TEST")
    print("=" * 70)

    result = ask_financial_question(request)

    print(f"\nQuestion: {result.question}")
    print(f"Status: {result.status}")

    print("\nFINANCIAL ANSWER")
    print("-" * 70)

    print(result.answer)

    print("\nCITED SOURCES")
    print("-" * 70)

    for source in result.sources:

        passage = source.passage

        print(
            f"[{source.source_id}] "
            f"{passage.ticker} "
            f"FY{passage.fiscal_year}"
        )

        print(f"Section: {passage.section_name}")
        print(f"Source: {passage.source_url}")
        print()

    print("\nAI QUALITY CONTROL")
    print("=" * 70)

    print(
        f"Citation validation: "
        f"{result.quality.citation_validation.valid}"
    )

    numeric = (
        result.quality.numerical_validation
    )

    print(
        f"Numerical validation: "
        f"{numeric.status}"
    )

    print(f"Numerical checks: {numeric.total_checks}")

    print(
        f"Passed numerical checks: "
        f"{numeric.passed_checks}"
    )

    print(
        f"Failed numerical checks: "
        f"{numeric.failed_checks}"
    )

    for check in numeric.checks:

        print(
            f"{check.value} | "
            f"{check.cited_sources} | "
            f"{check.reason}"
        )

    print(f"Quality errors: {result.quality.errors}")

    print("\nPERFORMANCE SUMMARY")
    print("=" * 70)

    print(f"Retrieval mode: {result.retrieval_mode}")
    print(f"Retrieved chunks: {result.retrieved_chunks}")
    print(f"Included sources: {result.included_sources}")
    print(f"Omitted chunks: {result.omitted_chunks}")
    print(f"Model: {result.model}")

    print(
        f"Retrieval latency: "
        f"{result.retrieval_ms:.2f} ms"
    )

    print(
        f"Generation latency: "
        f"{result.generation_ms:.2f} ms"
    )

    print(
        f"Total latency: "
        f"{result.total_ms:.2f} ms"
    )

    print(f"Prompt tokens: {result.prompt_tokens}")

    print(
        f"Completion tokens: "
        f"{result.completion_tokens}"
    )

    if result.status != "PASSED":

        raise RuntimeError(
            f"Service test returned {result.status}"
        )

    print()
    print("FINANCIAL AI SERVICE TEST PASSED")


if __name__ == "__main__":
    main()