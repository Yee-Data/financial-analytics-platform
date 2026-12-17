from datetime import date
from uuid import uuid4

import pytest

from rag.retrieval.models import (
    RetrievedChunk,
    RetrievalFilters,
    RetrievalResponse,
)

from rag.generation.retrieval_adapter import (
    context_from_retrieval,
)


def make_response(
    ticker="AAPL",
    fiscal_year=2025,
    section="7",
):

    chunk = RetrievedChunk(
        chunk_id=uuid4(),
        document_id="test-document",
        chunk_index=0,
        ticker=ticker,
        company_name="Test Company",
        fiscal_year=fiscal_year,
        section=section,
        section_name="Management Discussion and Analysis",
        accession_number="test-accession",
        filing_date=date(2025, 10, 31),
        report_date=date(2025, 9, 27),
        source_url="https://www.sec.gov/example",
        content="Test financial evidence.",
        token_count=4,
        start_char=0,
        end_char=24,
    )

    return RetrievalResponse(
        query="What drove financial performance?",
        filters=RetrievalFilters(
            ticker="AAPL",
            fiscal_year=2025,
            section="7",
        ),
        mode="hybrid",
        results=[chunk],
        execution_ms=10.0,
    )


def test_uuid_conversion():

    response = make_response()

    context = context_from_retrieval(response)

    assert (
        context.sources[0].passage.chunk_id
        == str(response.results[0].chunk_id)
    )


def test_metadata_preserved():

    context = context_from_retrieval(
        make_response()
    )

    passage = context.sources[0].passage

    assert passage.ticker == "AAPL"
    assert passage.fiscal_year == 2025
    assert passage.content == "Test financial evidence."


def test_ticker_mismatch():

    with pytest.raises(ValueError):

        context_from_retrieval(
            make_response(ticker="MSFT")
        )


def test_year_mismatch():

    with pytest.raises(ValueError):

        context_from_retrieval(
            make_response(fiscal_year=2024)
        )


def test_section_mismatch():

    with pytest.raises(ValueError):

        context_from_retrieval(
            make_response(section="1A")
        )


def test_empty_retrieval():

    response = make_response()
    response.results = []

    context = context_from_retrieval(response)

    assert context.source_count == 0