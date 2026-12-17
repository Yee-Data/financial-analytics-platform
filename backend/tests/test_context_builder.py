import json

import pytest

from rag.generation.context_builder import (
    EvidencePassage,
    build_evidence_context,
)


def make_passage(chunk_id, content=None):

    return EvidencePassage(
        chunk_id=chunk_id,
        ticker="AAPL",
        fiscal_year=2025,
        section_name="Business",
        content=content or "Apple generates revenue from products and services.",
        source_url="https://www.sec.gov/example",
    )


def test_single_passage():

    result = build_evidence_context([
        make_passage("chunk-1"),
    ])

    assert result.source_count == 1

    assert result.sources[0].source_id == "S1"

    assert (
        result.sources[0].passage.chunk_id
        == "chunk-1"
    )


def test_citation_order():

    result = build_evidence_context([
        make_passage("chunk-1"),
        make_passage("chunk-2"),
        make_passage("chunk-3"),
    ])

    assert [
        source.source_id
        for source in result.sources
    ] == ["S1", "S2", "S3"]


def test_duplicate_removal():

    result = build_evidence_context([
        make_passage("chunk-1"),
        make_passage("chunk-1"),
        make_passage("chunk-2"),
    ])

    assert result.source_count == 2


def test_maximum_passages():

    passages = [
        make_passage(f"chunk-{index}")
        for index in range(10)
    ]

    result = build_evidence_context(
        passages,
        max_passages=5,
    )

    assert result.source_count == 5
    assert len(result.omitted_chunk_ids) == 5


def test_context_budget():

    result = build_evidence_context(
        [
            make_passage(
                "chunk-1",
                "Financial evidence " * 1000,
            )
        ],
        max_context_chars=500,
    )

    assert result.source_count == 0

    assert (
        result.omitted_chunk_ids
        == ("chunk-1",)
    )

    assert result.character_count <= 500


def test_empty_passages():

    result = build_evidence_context([])

    assert result.source_count == 0
    assert json.loads(result.context) == []


def test_metadata_preservation():

    passage = make_passage("chunk-1")

    result = build_evidence_context([passage])

    assert result.sources[0].passage == passage


def test_json_serialization():

    result = build_evidence_context([
        make_passage(
            "chunk-1",
            'Management stated "revenue increased".',
        )
    ])

    records = json.loads(result.context)

    assert records[0]["source_id"] == "S1"

    assert records[0]["ticker"] == "AAPL"

    assert (
        records[0]["content"]
        == 'Management stated "revenue increased".'
    )


def test_invalid_context_budget():

    with pytest.raises(ValueError):

        build_evidence_context(
            [],
            max_context_chars=0,
        )


def test_invalid_passage_limit():

    with pytest.raises(ValueError):

        build_evidence_context(
            [],
            max_passages=0,
        )