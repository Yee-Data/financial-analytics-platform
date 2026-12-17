from uuid import UUID

from rag.config import (
    RRF_K,
    HYBRID_TOP_K,
    MAX_RETRIEVAL_TOP_K,
)

from rag.retrieval.models import RetrievedChunk


def reciprocal_rank_fusion(
    semantic_results: list[RetrievedChunk],
    keyword_results: list[RetrievedChunk],
    top_k: int = HYBRID_TOP_K,
    k: int = RRF_K,
) -> list[RetrievedChunk]:

    if k <= 0:
        raise ValueError("RRF k must be positive.")

    if not 1 <= top_k <= MAX_RETRIEVAL_TOP_K:
        raise ValueError("Invalid top_k value.")

    records: dict[UUID, RetrievedChunk] = {}
    scores: dict[UUID, float] = {}

    ranked_lists = [
        ("semantic", semantic_results),
        ("keyword", keyword_results),
    ]

    for mode, results in ranked_lists:

        seen = set()

        for rank, result in enumerate(
            results,
            start=1,
        ):

            chunk_id = result.chunk_id

            if chunk_id in seen:
                continue

            seen.add(chunk_id)

            if chunk_id not in records:

                records[chunk_id] = result.model_copy(
                    deep=True,
                    update={
                        "semantic_rank": None,
                        "keyword_rank": None,
                        "cosine_distance": None,
                        "keyword_score": None,
                        "rrf_score": None,
                    },
                )

                scores[chunk_id] = 0.0

            record = records[chunk_id]

            if mode == "semantic":

                record.semantic_rank = rank

                record.cosine_distance = (
                    result.cosine_distance
                )

            else:

                record.keyword_rank = rank

                record.keyword_score = (
                    result.keyword_score
                )

            scores[chunk_id] += 1 / (k + rank)

    fused_results = []

    for chunk_id, record in records.items():

        record.rrf_score = scores[chunk_id]

        fused_results.append(record)

    fused_results.sort(
        key=lambda result: (
            -result.rrf_score,
            str(result.chunk_id),
        )
    )

    return fused_results[:top_k]