from datetime import date
from uuid import UUID

import pytest

from rag.retrieval.fusion import (
    reciprocal_rank_fusion,
)

from rag.retrieval.models import RetrievedChunk


def make_chunk(number):

    return RetrievedChunk(
        chunk_id=UUID(int=number),
        document_id="test_document",
        chunk_index=number,
        ticker="MSFT",
        company_name="Microsoft",
        fiscal_year=2025,
        section="1A",
        section_name="Risk Factors",
        accession_number="test_accession",
        filing_date=date(2025, 7, 30),
        report_date=date(2025, 6, 30),
        source_url="https://www.sec.gov/test",
        content="Financial risk disclosure.",
        token_count=5,
        start_char=0,
        end_char=26,
    )


def test_empty_results():

    assert reciprocal_rank_fusion([], []) == []


def test_semantic_only():

    results = reciprocal_rank_fusion(
        [make_chunk(1), make_chunk(2)],
        [],
    )

    assert len(results) == 2
    assert results[0].semantic_rank == 1
    assert results[0].keyword_rank is None

    assert results[0].rrf_score == pytest.approx(
        1 / 61
    )


def test_keyword_only():

    results = reciprocal_rank_fusion(
        [],
        [make_chunk(1), make_chunk(2)],
    )

    assert len(results) == 2
    assert results[0].keyword_rank == 1
    assert results[0].semantic_rank is None


def test_overlap_receives_both_contributions():

    results = reciprocal_rank_fusion(
        [make_chunk(1), make_chunk(2)],
        [make_chunk(3), make_chunk(1)],
    )

    assert len(results) == 3

    first = results[0]

    assert first.chunk_id == UUID(int=1)
    assert first.semantic_rank == 1
    assert first.keyword_rank == 2

    assert first.rrf_score == pytest.approx(
        1 / 61 + 1 / 62
    )


def test_duplicate_within_method():

    results = reciprocal_rank_fusion(
        [make_chunk(1), make_chunk(1)],
        [],
    )

    assert len(results) == 1

    assert results[0].rrf_score == pytest.approx(
        1 / 61
    )


def test_top_k_limit():

    results = reciprocal_rank_fusion(
        [make_chunk(1), make_chunk(2)],
        [make_chunk(3), make_chunk(4)],
        top_k=2,
    )

    assert len(results) == 2


def test_deterministic_tie_breaking():

    results = reciprocal_rank_fusion(
        [make_chunk(2), make_chunk(1)],
        [make_chunk(1), make_chunk(2)],
    )

    assert results[0].rrf_score == pytest.approx(
        results[1].rrf_score
    )

    assert results[0].chunk_id == UUID(int=1)


def test_original_scores_preserved():

    semantic = make_chunk(1)
    keyword = make_chunk(1)

    semantic.cosine_distance = 0.25
    keyword.keyword_score = 0.85

    results = reciprocal_rank_fusion(
        [semantic],
        [keyword],
    )

    assert results[0].cosine_distance == 0.25
    assert results[0].keyword_score == 0.85


def test_input_not_modified():

    chunk = make_chunk(1)

    original = chunk.model_dump()

    reciprocal_rank_fusion([chunk], [])

    assert chunk.model_dump() == original


def test_custom_k():

    results = reciprocal_rank_fusion(
        [make_chunk(1)],
        [],
        k=10,
    )

    assert results[0].rrf_score == pytest.approx(
        1 / 11
    )


@pytest.mark.parametrize("k", [0, -1])
def test_invalid_k(k):

    with pytest.raises(ValueError):

        reciprocal_rank_fusion([], [], k=k)


@pytest.mark.parametrize("top_k", [0, -1, 41])
def test_invalid_top_k(top_k):

    with pytest.raises(ValueError):

        reciprocal_rank_fusion(
            [],
            [],
            top_k=top_k,
        )