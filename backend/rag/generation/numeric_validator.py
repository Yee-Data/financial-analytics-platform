import re

from dataclasses import dataclass
from decimal import Decimal

from rag.generation.context_builder import (
    EvidenceContext,
)


PERCENTAGE_PATTERN = re.compile(
    r"(?<![\w.,])"
    r"(?P<value>[-+−]?"
    r"(?:\d{1,3}(?:,\d{3})+|\d+)"
    r"(?:\.\d+)?)"
    r"\s*(?:%|percent\b(?!\s+points?\b))",
    re.IGNORECASE,
)

CITATION_PATTERN = re.compile(
    r"\[S([1-9][0-9]*)\]"
)


@dataclass(frozen=True)
class NumericCheck:

    value: str
    cited_sources: tuple
    supported: bool
    reason: str


@dataclass(frozen=True)
class NumericValidationResult:

    status: str
    total_checks: int
    passed_checks: int
    failed_checks: int
    checks: tuple


def extract_percentages(text):

    values = []

    for match in PERCENTAGE_PATTERN.finditer(text):

        raw_value = match.group("value")

        normalized = (
            raw_value
            .replace(",", "")
            .replace("−", "-")
        )

        values.append(
            Decimal(normalized)
        )

    return values


def validate_percentages(
    answer: str,
    context: EvidenceContext,
) -> NumericValidationResult:

    source_map = {
        source.source_id: source.passage.content
        for source in context.sources
    }

    checks = []

    paragraphs = re.split(
        r"\n\s*\n",
        answer,
    )

    for paragraph in paragraphs:

        percentages = extract_percentages(paragraph)

        if not percentages:
            continue

        cited_ids = tuple(
            dict.fromkeys(
                f"S{match}"
                for match in CITATION_PATTERN.findall(
                    paragraph
                )
            )
        )

        evidence_values = set()

        for source_id in cited_ids:

            if source_id in source_map:

                evidence_values.update(
                    extract_percentages(
                        source_map[source_id]
                    )
                )

        for percentage in percentages:

            supported = (
                percentage in evidence_values
            )

            if not cited_ids:

                reason = "No citation in paragraph"

            elif supported:

                reason = (
                    "Percentage found in cited evidence"
                )

            else:

                reason = (
                    "Percentage not found in cited evidence"
                )

            checks.append(
                NumericCheck(
                    value=f"{percentage}%",
                    cited_sources=cited_ids,
                    supported=supported,
                    reason=reason,
                )
            )

    passed = sum(
        check.supported
        for check in checks
    )

    failed = len(checks) - passed

    if not checks:

        status = "NOT_APPLICABLE"

    elif failed:

        status = "FAILED"

    else:

        status = "PASSED"

    return NumericValidationResult(
        status=status,
        total_checks=len(checks),
        passed_checks=passed,
        failed_checks=failed,
        checks=tuple(checks),
    )