from rag.generation.context_builder import (
    EvidencePassage,
    build_evidence_context,
)

from rag.generation.quality_gate import (
    evaluate_answer_quality,
)

from rag.generation.prompts import (
    INSUFFICIENT_EVIDENCE_MESSAGE,
)


def make_context():

    return build_evidence_context([
        EvidencePassage(
            chunk_id="test-1",
            ticker="NVDA",
            fiscal_year=2025,
            section_name="MD&A",
            content=(
                "Networking revenue grew 51% "
                "due to increased AI demand."
            ),
            source_url="https://www.sec.gov/example",
        ),
    ])


def test_valid_financial_answer():

    result = evaluate_answer_quality(
        "Networking revenue grew 51% [S1].",
        make_context(),
    )

    assert result.approved
    assert result.status == "PASSED"


def test_invalid_citation():

    result = evaluate_answer_quality(
        "Networking revenue grew 51% [S9].",
        make_context(),
    )

    assert not result.approved

    assert "UNKNOWN_SOURCE_IDS" in result.errors


def test_unsupported_percentage():

    result = evaluate_answer_quality(
        "Networking revenue grew 99% [S1].",
        make_context(),
    )

    assert not result.approved

    assert (
        "UNSUPPORTED_PERCENTAGES"
        in result.errors
    )


def test_qualitative_answer():

    result = evaluate_answer_quality(
        "AI demand contributed to growth [S1].",
        make_context(),
    )

    assert result.approved

    assert (
        result.numerical_validation.status
        == "NOT_APPLICABLE"
    )


def test_truncated_answer():

    result = evaluate_answer_quality(
        "Networking revenue grew 51% [S1].",
        make_context(),
        done_reason="length",
    )

    assert not result.approved

    assert "INCOMPLETE_GENERATION" in result.errors


def test_abstention():

    result = evaluate_answer_quality(
        INSUFFICIENT_EVIDENCE_MESSAGE,
        build_evidence_context([]),
    )

    assert result.status == "ABSTAINED"
    assert not result.approved


def test_missing_citations():

    result = evaluate_answer_quality(
        "Networking revenue grew 51%.",
        make_context(),
    )

    assert not result.approved

    assert "MISSING_CITATIONS" in result.errors


def test_empty_answer():

    result = evaluate_answer_quality(
        "",
        make_context(),
    )

    assert not result.approved
    assert result.status == "FAILED"

def test_mixed_abstention_with_citations():

    answer = (
        f"{INSUFFICIENT_EVIDENCE_MESSAGE}\n\n"
        "The requested metric is unavailable [S1]."
    )

    result = evaluate_answer_quality(
        answer,
        make_context(),
    )

    assert not result.approved
    assert result.status == "FAILED"

    assert (
        "MIXED_ABSTENTION_RESPONSE"
        in result.errors
    )


def test_mixed_abstention_after_claim():

    answer = (
        "Networking revenue grew 51% [S1].\n\n"
        f"{INSUFFICIENT_EVIDENCE_MESSAGE}"
    )

    result = evaluate_answer_quality(
        answer,
        make_context(),
    )

    assert not result.approved
    assert result.status == "FAILED"

    assert (
        "MIXED_ABSTENTION_RESPONSE"
        in result.errors
    )


def test_mixed_abstention_case_whitespace():

    answer = (
        INSUFFICIENT_EVIDENCE_MESSAGE
        .lower()
        .replace(" ", "\n", 1)
        + " [S1]"
    )

    result = evaluate_answer_quality(
        answer,
        make_context(),
    )

    assert not result.approved
    assert result.status == "FAILED"

    assert (
        "MIXED_ABSTENTION_RESPONSE"
        in result.errors
    )


def test_exact_abstention_with_evidence():

    result = evaluate_answer_quality(
        INSUFFICIENT_EVIDENCE_MESSAGE,
        make_context(),
    )

    assert result.status == "ABSTAINED"
    assert not result.approved


def test_supported_partial_answer():

    answer = (
        "Networking revenue grew 51% [S1].\n\n"
        "The provided evidence does not establish "
        "total revenue."
    )

    result = evaluate_answer_quality(
        answer,
        make_context(),
    )

    assert result.approved
    assert result.status == "PASSED"