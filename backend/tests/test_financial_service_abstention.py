from rag.generation.prompts import (
    INSUFFICIENT_EVIDENCE_MESSAGE,
)

from rag.generation.service import (
    ask_financial_question,
)

from rag.retrieval.models import (
    RetrievalFilters,
    RetrievalRequest,
    RetrievalResponse,
)


class ForbiddenLLM:

    def chat(self, messages):
        raise AssertionError(
            "LLM must not be called without evidence."
        )


def test_abstain_without_evidence():

    request = RetrievalRequest(
        query="What was Tesla's FY2025 revenue?",
        filters=RetrievalFilters(
            ticker="TSLA",
            fiscal_year=2025,
        ),
        top_k=5,
    )

    def empty_retrieval(request):

        return RetrievalResponse(
            query=request.query,
            filters=request.filters,
            mode="hybrid",
            results=[],
            execution_ms=0.0,
        )

    result = ask_financial_question(
        request=request,
        client=ForbiddenLLM(),
        retrieval_function=empty_retrieval,
    )

    assert result.status == "ABSTAINED"
    assert result.answer == INSUFFICIENT_EVIDENCE_MESSAGE
    assert result.retrieved_chunks == 0
    assert result.included_sources == 0
    assert result.model is None
    assert result.sources == ()
    assert result.generation_ms == 0.0
    assert result.prompt_tokens == 0
    assert result.completion_tokens == 0