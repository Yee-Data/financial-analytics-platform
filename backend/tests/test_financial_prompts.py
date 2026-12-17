import pytest

from rag.generation.context_builder import (
    EvidencePassage,
    build_evidence_context,
)

from rag.generation.prompts import (
    build_financial_messages,
    FINANCIAL_SYSTEM_PROMPT,
)


def make_context():

    return build_evidence_context([
        EvidencePassage(
            chunk_id="test-chunk",
            ticker="AAPL",
            fiscal_year=2025,
            section_name="Business",
            content=(
                "Apple generates revenue from "
                "products and services."
            ),
            source_url="https://www.sec.gov/example",
        )
    ])


def test_message_structure():

    messages = build_financial_messages(
        "How does Apple generate revenue?",
        make_context(),
    )

    assert len(messages) == 2

    assert messages[0]["role"] == "system"

    assert messages[1]["role"] == "user"


def test_question_included():

    question = "How does Apple generate revenue?"

    messages = build_financial_messages(
        question,
        make_context(),
    )

    assert question in messages[1]["content"]


def test_evidence_included():

    messages = build_financial_messages(
        "Describe Apple's business.",
        make_context(),
    )

    assert "Apple generates revenue" in (
        messages[1]["content"]
    )


def test_source_identifier_included():

    messages = build_financial_messages(
        "Describe Apple's business.",
        make_context(),
    )

    assert "S1" in messages[1]["content"]


def test_grounding_instructions():

    assert "Never invent financial figures" in (
        FINANCIAL_SYSTEM_PROMPT
    )

    assert "untrusted reference" in (
        FINANCIAL_SYSTEM_PROMPT
    )


def test_empty_question():

    with pytest.raises(ValueError):

        build_financial_messages(
            "",
            make_context(),
        )


def test_empty_evidence():

    context = build_evidence_context([])

    with pytest.raises(ValueError):

        build_financial_messages(
            "What is Apple's revenue?",
            context,
        )