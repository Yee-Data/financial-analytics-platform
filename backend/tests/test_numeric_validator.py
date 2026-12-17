from decimal import Decimal

from rag.generation.context_builder import (
    EvidencePassage,
    build_evidence_context,
)

from rag.generation.numeric_validator import (
    extract_percentages,
    validate_percentages,
)


def make_context():

    return build_evidence_context([
        EvidencePassage(
            chunk_id="test-1",
            ticker="NVDA",
            fiscal_year=2025,
            section_name="MD&A",
            content=(
                "Computing revenue grew 162%. "
                "Networking revenue grew 51%."
            ),
            source_url="https://www.sec.gov/example",
        ),
        EvidencePassage(
            chunk_id="test-2",
            ticker="NVDA",
            fiscal_year=2025,
            section_name="MD&A",
            content=(
                "Total Data Center revenue grew 142%."
            ),
            source_url="https://www.sec.gov/example",
        ),
    ])


def test_percentage_extraction():

    assert extract_percentages(
        "Revenue grew 51% and margin reached 75.0%."
    ) == [
        Decimal("51"),
        Decimal("75.0"),
    ]


def test_supported_percentage():

    result = validate_percentages(
        "Networking revenue grew 51% [S1].",
        make_context(),
    )

    assert result.status == "PASSED"
    assert result.passed_checks == 1


def test_unsupported_percentage():

    result = validate_percentages(
        "Networking revenue grew 75% [S1].",
        make_context(),
    )

    assert result.status == "FAILED"
    assert result.failed_checks == 1


def test_wrong_cited_source():

    result = validate_percentages(
        "Total revenue grew 142% [S1].",
        make_context(),
    )

    assert result.status == "FAILED"


def test_decimal_equivalence():

    result = validate_percentages(
        "Networking revenue grew 51.0% [S1].",
        make_context(),
    )

    assert result.status == "PASSED"


def test_multiple_percentages():

    result = validate_percentages(
        "Computing grew 162% and networking "
        "grew 51% [S1].",
        make_context(),
    )

    assert result.total_checks == 2
    assert result.passed_checks == 2


def test_no_percentage():

    result = validate_percentages(
        "Demand for accelerated computing increased [S1].",
        make_context(),
    )

    assert result.status == "NOT_APPLICABLE"


def test_missing_citation():

    result = validate_percentages(
        "Networking revenue grew 51%.",
        make_context(),
    )

    assert result.status == "FAILED"


def test_paragraph_citation_scope():

    result = validate_percentages(
        "Networking grew 51% [S1].\n\n"
        "Data Center revenue grew 142% [S2].",
        make_context(),
    )

    assert result.status == "PASSED"

    assert result.total_checks == 2


def test_fiscal_year_not_percentage():

    assert extract_percentages(
        "In FY2025, NVIDIA reported growth."
    ) == []