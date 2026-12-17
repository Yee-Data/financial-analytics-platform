import re


GROUPED_CITATION_PATTERN = re.compile(
    r"(?<!\[)\[\s*"
    r"(S[1-9][0-9]*(?:\s*,\s*S[1-9][0-9]*)+)"
    r"\s*\](?!\])"
)


def normalize_citations(answer: str) -> str:
    """
    Convert grouped citations into individual citations.

    Example:
        [S1, S2, S3] -> [S1] [S2] [S3]

    This function does not:
    - Invent source references.
    - Remove unknown source references.
    - Modify financial values.
    - Correct unsupported financial claims.
    """

    def replace_group(match: re.Match) -> str:

        source_ids = match.group(1).split(",")

        return " ".join(
            f"[{source_id.strip()}]"
            for source_id in source_ids
        )

    return GROUPED_CITATION_PATTERN.sub(
        replace_group,
        answer,
    )