import re

from dataclasses import dataclass

from rag.generation.context_builder import (
    EvidenceContext,
)

from rag.generation.prompts import (
    INSUFFICIENT_EVIDENCE_MESSAGE,
)


CITATION_PATTERN = re.compile(
    r"\[S([1-9][0-9]*)\]"
)


@dataclass(frozen=True)
class CitationValidationResult:

    valid: bool
    abstained: bool

    cited_source_ids: tuple
    unknown_source_ids: tuple
    malformed_citations: tuple

    errors: tuple


def validate_citations(
    answer: str,
    context: EvidenceContext,
) -> CitationValidationResult:

    answer = answer.strip()

    allowed_ids = {
        source.source_id
        for source in context.sources
    }

    errors = []

    if answer == INSUFFICIENT_EVIDENCE_MESSAGE:

        return CitationValidationResult(
            valid=True,
            abstained=True,
            cited_source_ids=(),
            unknown_source_ids=(),
            malformed_citations=(),
            errors=(),
        )

    # Reject mixed or noncanonical abstention responses.

    normalized_answer = " ".join(
        answer.casefold().split()
    )

    normalized_abstention = " ".join(
        INSUFFICIENT_EVIDENCE_MESSAGE.casefold().split()
    ).rstrip(".")

    if normalized_abstention in normalized_answer:
        errors.append("MIXED_ABSTENTION_RESPONSE")

    if not answer:

        errors.append("EMPTY_ANSWER")

    # Extract citation identifiers.

    cited_ids = tuple(
        dict.fromkeys(
            f"S{match}"
            for match in CITATION_PATTERN.findall(
                answer
            )
        )
    )

    # Identify references to unavailable evidence.

    unknown_ids = tuple(
        source_id
        for source_id in cited_ids
        if source_id not in allowed_ids
    )

    # Detect nonstandard bracketed references.

    bracket_groups = re.findall(
        r"\[[^\[\]\n]*\]",
        answer,
    )

    malformed = [
        group
        for group in bracket_groups
        if not CITATION_PATTERN.fullmatch(group)
    ]

    remaining_text = re.sub(
        r"\[[^\[\]\n]*\]",
        "",
        answer,
    )

    if "[" in remaining_text or "]" in remaining_text:

        malformed.append(
            "Unmatched citation brackets"
        )

    if not cited_ids:

        errors.append("MISSING_CITATIONS")

    if unknown_ids:

        errors.append("UNKNOWN_SOURCE_IDS")

    if malformed:

        errors.append("MALFORMED_CITATIONS")

    if not allowed_ids:

        errors.append("NO_AVAILABLE_EVIDENCE")

    return CitationValidationResult(
        valid=not errors,
        abstained=False,
        cited_source_ids=cited_ids,
        unknown_source_ids=unknown_ids,
        malformed_citations=tuple(malformed),
        errors=tuple(errors),
    )