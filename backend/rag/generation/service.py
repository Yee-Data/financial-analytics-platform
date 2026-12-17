
from dataclasses import dataclass
from time import perf_counter

from rag.retrieval.models import RetrievalRequest
from rag.retrieval.service import hybrid_search

from rag.generation.retrieval_adapter import (
    context_from_retrieval,
)

from rag.generation.prompts import (
    build_financial_messages,
    INSUFFICIENT_EVIDENCE_MESSAGE,
)

from rag.generation.ollama_client import OllamaClient

from rag.generation.citation_normalizer import (
    normalize_citations,
)

from rag.generation.quality_gate import (
    QualityGateResult,
    evaluate_answer_quality,
)


MAX_GENERATION_ATTEMPTS = 2


VALIDATION_FAILURE_MESSAGE = (
    "The generated answer did not pass our financial "
    "evidence validation checks. Please refine the "
    "question and try again."
)


@dataclass(frozen=True)
class FinancialAnswer:

    question: str
    status: str
    answer: str
    sources: tuple

    retrieval_mode: str
    retrieved_chunks: int
    included_sources: int
    omitted_chunks: int
    context_characters: int

    retrieval_ms: float
    generation_ms: float
    total_ms: float

    model: str | None
    prompt_tokens: int
    completion_tokens: int

    quality: QualityGateResult

    generation_attempts: int = 0
    initial_quality_errors: tuple = ()


def ask_financial_question(
    request: RetrievalRequest,
    client=None,
    retrieval_function=None,
) -> FinancialAnswer:

    started_at = perf_counter()

    # 1. Retrieve evidence once.

    retrieve = (
        retrieval_function
        if retrieval_function is not None
        else hybrid_search
    )

    response = retrieve(request)

    if response.filters != request.filters:
        raise ValueError(
            "Retrieval response filters do not "
            "match request filters."
        )

    # 2. Build evidence context.

    context = context_from_retrieval(response)

    # 3. Initialize generation metrics.

    model = None
    generation_ms = 0.0
    prompt_tokens = 0
    completion_tokens = 0
    generation_attempts = 0
    initial_quality_errors = ()

    # 4. Abstain immediately if evidence is absent.

    if context.source_count == 0:

        draft_answer = INSUFFICIENT_EVIDENCE_MESSAGE

        quality = evaluate_answer_quality(
            answer=draft_answer,
            context=context,
            done_reason="stop",
        )

    else:

        # 5. Prepare generation messages.

        messages = build_financial_messages(
            question=request.query,
            evidence_context=context,
        )

        llm = (
            client
            if client is not None
            else OllamaClient()
        )

        # 6. Perform bounded generation attempts.

        for attempt in range(MAX_GENERATION_ATTEMPTS):

            generation = llm.chat(messages)

            generation_attempts += 1

            model = generation.model

            generation_ms += generation.latency_ms
            prompt_tokens += generation.prompt_tokens
            completion_tokens += generation.completion_tokens

            draft_answer = normalize_citations(
                generation.answer
            )

            # Validate every generated answer.

            quality = evaluate_answer_quality(
                answer=draft_answer,
                context=context,
                done_reason=generation.done_reason,
            )

            if attempt == 0:
                initial_quality_errors = tuple(
                    quality.errors
                )

            # Stop immediately for valid answers
            # and valid abstentions.

            if quality.status != "FAILED":
                break

            # Never exceed the maximum attempts.

            if attempt + 1 >= MAX_GENERATION_ATTEMPTS:
                break

            # 7. Prepare corrective feedback.

            errors = ", ".join(quality.errors)

            feedback = (
                "\n\nCORRECTIVE GENERATION INSTRUCTIONS:\n"
                "Your previous answer failed these automated "
                f"validation checks: {errors}.\n"
                "Generate a new answer using only the "
                "provided evidence.\n"
                "Every factual paragraph must include "
                "citations to its supporting sources.\n"
                "Use individual citations such as [S1] [S2].\n"
                "Use only source IDs provided in the evidence.\n"
                "Include numerical claims only when directly "
                "supported by the cited source.\n"
                "Do not invent facts or references.\n"
                "If the evidence is insufficient, respond "
                "exactly with this message:\n"
                f"{INSUFFICIENT_EVIDENCE_MESSAGE}"
            )

            # Reuse the original evidence and question.
            # Do not retrieve again or include the failed draft.

            messages = [
                dict(message)
                for message in messages
            ]

            messages[-1]["content"] += feedback

    # 8. Determine the final response.

    if quality.status == "ABSTAINED":

        final_answer = INSUFFICIENT_EVIDENCE_MESSAGE
        final_sources = ()

    elif quality.approved:

        final_answer = draft_answer

        cited_ids = set(
            quality.citation_validation.cited_source_ids
        )

        final_sources = tuple(
            source
            for source in context.sources
            if source.source_id in cited_ids
        )

    else:

        final_answer = VALIDATION_FAILURE_MESSAGE
        final_sources = ()

    # 9. Calculate total execution latency.

    total_ms = (
        perf_counter() - started_at
    ) * 1000

    # 10. Return the standardized financial response.

    return FinancialAnswer(
        question=request.query,
        status=quality.status,
        answer=final_answer,
        sources=final_sources,
        retrieval_mode=response.mode,
        retrieved_chunks=len(response.results),
        included_sources=context.source_count,
        omitted_chunks=len(context.omitted_chunk_ids),
        context_characters=context.character_count,
        retrieval_ms=response.execution_ms,
        generation_ms=generation_ms,
        total_ms=total_ms,
        model=model,
        prompt_tokens=prompt_tokens,
        completion_tokens=completion_tokens,
        quality=quality,
        generation_attempts=generation_attempts,
        initial_quality_errors=initial_quality_errors,
    )
