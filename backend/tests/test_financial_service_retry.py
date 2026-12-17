
from datetime import date
from types import SimpleNamespace
from uuid import uuid4

import pytest

from rag.generation.service import (
    ask_financial_question,
)

from rag.generation.prompts import (
    INSUFFICIENT_EVIDENCE_MESSAGE,
)

from rag.retrieval.models import (
    RetrievalFilters,
    RetrievalRequest,
    RetrievalResponse,
    RetrievedChunk,
)


VALID_ANSWER = (
    "The company faces cybersecurity disruption risks. [S1]"
)

INVALID_ANSWER = (
    "The company faces cybersecurity disruption risks."
)


class MockLLM:

    def __init__(self, answers):

        self.answers = iter(answers)
        self.calls = 0
        self.messages = []

    def chat(self, messages):

        self.calls += 1

        self.messages.append(
            [dict(message) for message in messages]
        )

        return SimpleNamespace(
            answer=next(self.answers),
            model="mock-llm",
            latency_ms=100.0,
            prompt_tokens=100,
            completion_tokens=20,
            done_reason="stop",
        )


@pytest.fixture
def request_data():

    return RetrievalRequest(
        query="What cybersecurity risks does the company face?",
        filters=RetrievalFilters(
            ticker="AAPL",
            fiscal_year=2025,
        ),
        top_k=5,
    )


@pytest.fixture
def evidence_chunk():

    content = (
        "The company faces cybersecurity disruption risks."
    )

    return RetrievedChunk(
        chunk_id=uuid4(),
        document_id=str(uuid4()),
        chunk_index=0,
        ticker="AAPL",
        company_name="Apple Inc.",
        fiscal_year=2025,
        section="1A",
        section_name="Risk Factors",
        accession_number="TEST-ACCESSION",
        filing_date=date(2025, 10, 31),
        report_date=date(2025, 9, 27),
        source_url="https://example.com/test-filing",
        content=content,
        token_count=10,
        start_char=0,
        end_char=len(content),
    )


@pytest.mark.parametrize(
    "answers, expected_status, expected_attempts",
    [
        (
            [VALID_ANSWER],
            "PASSED",
            1,
        ),
        (
            [INVALID_ANSWER, VALID_ANSWER],
            "PASSED",
            2,
        ),
        (
            [INVALID_ANSWER, INVALID_ANSWER],
            "FAILED",
            2,
        ),
        (
            [INSUFFICIENT_EVIDENCE_MESSAGE],
            "ABSTAINED",
            1,
        ),
        (
            [
                INVALID_ANSWER,
                INSUFFICIENT_EVIDENCE_MESSAGE,
            ],
            "ABSTAINED",
            2,
        ),
    ],
)
def test_bounded_regeneration(
    request_data,
    evidence_chunk,
    answers,
    expected_status,
    expected_attempts,
):

    client = MockLLM(answers)

    retrieval_calls = []

    def mock_retrieval(request):

        retrieval_calls.append(request)

        return RetrievalResponse(
            query=request.query,
            filters=request.filters,
            mode="hybrid",
            results=[evidence_chunk],
            execution_ms=10.0,
        )

    result = ask_financial_question(
        request=request_data,
        client=client,
        retrieval_function=mock_retrieval,
    )

    assert result.status == expected_status

    assert (
        result.generation_attempts
        == expected_attempts
    )

    assert client.calls == expected_attempts

    # Retrieval must happen only once.

    assert len(retrieval_calls) == 1

    # Generation metrics must be cumulative.

    assert result.generation_ms == (
        100.0 * expected_attempts
    )

    assert result.prompt_tokens == (
        100 * expected_attempts
    )

    assert result.completion_tokens == (
        20 * expected_attempts
    )

    if expected_attempts == 2:

        assert (
            "MISSING_CITATIONS"
            in result.initial_quality_errors
        )

        assert (
            "CORRECTIVE GENERATION INSTRUCTIONS"
            in client.messages[1][-1]["content"]
        )

    if expected_status != "PASSED":
        assert result.sources == ()
