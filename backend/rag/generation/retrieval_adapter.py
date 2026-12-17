from rag.retrieval.models import RetrievalResponse

from rag.generation.context_builder import (
    EvidencePassage,
    EvidenceContext,
    build_evidence_context,
)


def context_from_retrieval(
    response: RetrievalResponse,
    max_passages: int = 5,
    max_context_chars: int = 8000,
) -> EvidenceContext:

    passages = []

    filters = response.filters

    for chunk in response.results:

        # Verify metadata constraints.

        if (
            filters.ticker is not None
            and chunk.ticker != filters.ticker
        ):
            raise ValueError(
                f"Ticker mismatch: {chunk.chunk_id}"
            )

        if (
            filters.fiscal_year is not None
            and chunk.fiscal_year != filters.fiscal_year
        ):
            raise ValueError(
                f"Fiscal year mismatch: {chunk.chunk_id}"
            )

        if (
            filters.section is not None
            and chunk.section != filters.section
        ):
            raise ValueError(
                f"Section mismatch: {chunk.chunk_id}"
            )

        passage = EvidencePassage(
            chunk_id=str(chunk.chunk_id),
            ticker=chunk.ticker,
            fiscal_year=chunk.fiscal_year,
            section_name=chunk.section_name,
            content=chunk.content,
            source_url=chunk.source_url,
        )

        passages.append(passage)

    return build_evidence_context(
        passages=passages,
        max_passages=max_passages,
        max_context_chars=max_context_chars,
    )
