from rag.retrieval.models import (
    RetrievalRequest,
    RetrievalFilters,
)

from rag.retrieval.service import hybrid_search

from rag.generation.retrieval_adapter import (
    context_from_retrieval,
)

from rag.generation.prompts import (
    build_financial_messages,
    INSUFFICIENT_EVIDENCE_MESSAGE,
)

from rag.generation.ollama_client import (
    OllamaClient,
)

from rag.generation.citation_validator import (
    validate_citations,
)


def main():

    question = (
        "What factors contributed to NVIDIA's "
        "Data Center revenue growth in FY2025?"
    )

    print("=" * 70)
    print("FINANCIAL RAG GENERATION TEST")
    print("=" * 70)

    print(f"\nQuestion: {question}")

    request = RetrievalRequest(
        query=question,
        filters=RetrievalFilters(
            ticker="NVDA",
            fiscal_year=2025,
        ),
        top_k=5,
    )

    # 1. Retrieve evidence.

    response = hybrid_search(request)

    print("\nRETRIEVAL SUMMARY")
    print("-" * 70)

    print(f"Mode: {response.mode}")
    print(f"Retrieved chunks: {len(response.results)}")

    print(
        f"Retrieval latency: "
        f"{response.execution_ms:.2f} ms"
    )

    # 2. Build evidence context.

    context = context_from_retrieval(response)

    print("\nEVIDENCE CONTEXT")
    print("-" * 70)

    print(f"Sources included: {context.source_count}")

    print(
        f"Context characters: "
        f"{context.character_count}"
    )

    print(
        f"Omitted chunks: "
        f"{len(context.omitted_chunk_ids)}"
    )

    if context.source_count == 0:

        print(INSUFFICIENT_EVIDENCE_MESSAGE)

        return

    # 3. Prepare financial prompt.

    messages = build_financial_messages(
        question=question,
        evidence_context=context,
    )

    # 4. Generate financial answer.

    client = OllamaClient()

    print("\nGenerating financial answer...")

    result = client.chat(messages)

    if result.done_reason == "length":

        raise RuntimeError(
            "Model output was truncated"
        )

    # 5. Validate citations.

    validation = validate_citations(
        answer=result.answer,
        context=context,
    )

    print("\nCITATION VALIDATION")
    print("-" * 70)

    print(f"Valid: {validation.valid}")
    print(f"Abstained: {validation.abstained}")

    print(
        f"Cited sources: "
        f"{validation.cited_source_ids}"
    )

    print(
        f"Unknown sources: "
        f"{validation.unknown_source_ids}"
    )

    print(
        f"Malformed citations: "
        f"{validation.malformed_citations}"
    )

    print(f"Errors: {validation.errors}")

    if not validation.valid:

        raise RuntimeError(
            "Generated answer failed citation validation"
        )

    # 6. Display answer.

    print("\nGENERATED FINANCIAL ANSWER")
    print("=" * 70)

    print(result.answer)

    # 7. Display cited source information.

    print("\nSOURCE REFERENCES")
    print("=" * 70)

    for source in context.sources:

        if source.source_id not in validation.cited_source_ids:
            continue

        passage = source.passage

        print(f"\n[{source.source_id}]")

        print(f"Company: {passage.ticker}")

        print(f"Fiscal year: {passage.fiscal_year}")

        print(f"Section: {passage.section_name}")

        print(f"Chunk ID: {passage.chunk_id}")

        print(f"Source: {passage.source_url}")

    # 8. Report generation statistics.

    print("\nGENERATION PERFORMANCE")
    print("=" * 70)

    print(f"Model: {result.model}")

    print(
        f"Generation latency: "
        f"{result.latency_ms:.2f} ms"
    )

    print(
        f"Prompt tokens: "
        f"{result.prompt_tokens}"
    )

    print(
        f"Completion tokens: "
        f"{result.completion_tokens}"
    )

    print(
        f"Completion reason: "
        f"{result.done_reason}"
    )

    print()

    print("FINANCIAL GENERATION SMOKE TEST PASSED")


if __name__ == "__main__":
    main()