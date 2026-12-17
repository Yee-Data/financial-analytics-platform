from time import perf_counter

from rag.config import (
    VECTOR_TOP_K,
    KEYWORD_TOP_K,
    RRF_K,
)

from rag.retrieval.models import (
    RetrievalRequest,
    RetrievalResponse,
)

from rag.retrieval.semantic import semantic_search

from rag.retrieval.keyword import keyword_search

from rag.retrieval.fusion import (
    reciprocal_rank_fusion,
)

from rag.retrieval.query import (
    prepare_keyword_query,
)


def hybrid_search(
    request: RetrievalRequest,
) -> RetrievalResponse:

    started_at = perf_counter()

    # 1. Prepare semantic retrieval request.

    semantic_request = RetrievalRequest(
        query=request.query,
        filters=request.filters,
        top_k=max(
            VECTOR_TOP_K,
            request.top_k,
        ),
    )

    # 2. Execute semantic retrieval.

    semantic_response = semantic_search(
        semantic_request
    )

    # 3. Prepare keyword query.

    keyword_query = prepare_keyword_query(
        request.query,
        request.filters,
    )

    keyword_results = []

    # 4. Execute keyword retrieval if
    # meaningful search terms remain.

    if keyword_query:

        keyword_request = RetrievalRequest(
            query=keyword_query,
            filters=request.filters,
            top_k=max(
                KEYWORD_TOP_K,
                request.top_k,
            ),
        )

        keyword_response = keyword_search(
            keyword_request
        )

        keyword_results = (
            keyword_response.results
        )

    # 5. Combine and deduplicate results.

    fused_results = reciprocal_rank_fusion(
        semantic_results=(
            semantic_response.results
        ),
        keyword_results=keyword_results,
        top_k=request.top_k,
        k=RRF_K,
    )

    # 6. Return standardized response.

    execution_ms = (
        perf_counter() - started_at
    ) * 1000

    return RetrievalResponse(
        query=request.query,
        filters=request.filters,
        mode="hybrid",
        results=fused_results,
        execution_ms=execution_ms,
    )