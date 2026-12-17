from dataclasses import dataclass

from rag.generation.context_builder import (
    EvidenceContext,
)

from rag.generation.citation_validator import (
    CitationValidationResult,
    validate_citations,
)

from rag.generation.numeric_validator import (
    NumericValidationResult,
    validate_percentages,
)


@dataclass(frozen=True)
class QualityGateResult:

    status: str

    approved: bool

    citation_validation: CitationValidationResult

    numerical_validation: NumericValidationResult

    errors: tuple


def evaluate_answer_quality(
    answer: str,
    context: EvidenceContext,
    done_reason: str = "stop",
) -> QualityGateResult:

    citation_result = validate_citations(
        answer=answer,
        context=context,
    )

    numeric_result = validate_percentages(
        answer=answer,
        context=context,
    )

    errors = list(
        citation_result.errors
    )

    if done_reason != "stop":

        errors.append(
            "INCOMPLETE_GENERATION"
        )

    if numeric_result.status == "FAILED":

        errors.append(
            "UNSUPPORTED_PERCENTAGES"
        )

    if errors:

        status = "FAILED"

    elif citation_result.abstained:

        status = "ABSTAINED"

    else:

        status = "PASSED"

    return QualityGateResult(
        status=status,
        approved=status == "PASSED",
        citation_validation=citation_result,
        numerical_validation=numeric_result,
        errors=tuple(errors),
    )   