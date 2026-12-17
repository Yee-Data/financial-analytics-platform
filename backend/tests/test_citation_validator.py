from rag.generation.context_builder import (
    EvidencePassage,
    build_evidence_context,
)

from rag.generation.citation_validator import (
    validate_citations,
)

from rag.generation.prompts import (
    INSUFFICIENT_EVIDENCE_MESSAGE,
)


def make_context():

    return build_evidence_context([
        EvidencePassage(
            chunk_id="test-1",
            ticker="AAPL",
            fiscal_year=2025,
            section_name="Business",
            content="Synthetic financial evidence.",
            source_url="https://www.sec.gov/example",
        ),
        EvidencePassage(
            chunk_id="test-2",
            ticker="AAPL",
            fiscal_year=2025,
            section_name="Management Discussion",
            content="Synthetic supporting evidence.",
            source_url="https://www.sec.gov/example",
        ),
    ])


def test_valid_citation():

    result = validate_citations(
        "Revenue increased [S1].",
        make_context(),
    )

    assert result.valid


def test_multiple_citations():

    result = validate_citations(
        "Revenue increased [S1] [S2].",
        make_context(),
    )

    assert result.valid

    assert result.cited_source_ids == (
        "S1", "S2"
    )


def test_duplicate_citation():

    result = validate_citations(
        "Revenue increased [S1]. Sales also grew [S1].",
        make_context(),
    )

    assert result.valid
    assert result.cited_source_ids == ("S1",)


def test_unknown_source():

    result = validate_citations(
        "Revenue increased [S9].",
        make_context(),
    )

    assert not result.valid

    assert result.unknown_source_ids == (
        "S9",
    )


def test_missing_citation():

    result = validate_citations(
        "Revenue increased.",
        make_context(),
    )

    assert not result.valid

    assert "MISSING_CITATIONS" in result.errors


def test_malformed_citation():

    result = validate_citations(
        "Revenue increased [S1, S2].",
        make_context(),
    )

    assert not result.valid

    assert "MALFORMED_CITATIONS" in result.errors


def test_unmatched_brackets():

    result = validate_citations(
        "Revenue increased [S1.",
        make_context(),
    )

    assert not result.valid


def test_empty_answer():

    result = validate_citations(
        "",
        make_context(),
    )

    assert not result.valid

    assert "EMPTY_ANSWER" in result.errors


def test_no_evidence():

    result = validate_citations(
        "Revenue increased [S1].",
        build_evidence_context([]),
    )

    assert not result.valid


def test_valid_abstention():

    result = validate_citations(
        INSUFFICIENT_EVIDENCE_MESSAGE,
        build_evidence_context([]),
    )

    assert result.valid
    assert result.abstained