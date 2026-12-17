import pytest

from rag.generation.citation_normalizer import (
    normalize_citations,
)


@pytest.mark.parametrize(
    "original, expected",
    [
        (
            "[S1, S2]",
            "[S1] [S2]",
        ),
        (
            "[S1, S3, S4]",
            "[S1] [S3] [S4]",
        ),
        (
            "[S1,S2,S3]",
            "[S1] [S2] [S3]",
        ),
        (
            "[ S1, S2 ]",
            "[S1] [S2]",
        ),
        (
            "[S1]",
            "[S1]",
        ),
        (
            "[S1] [S2]",
            "[S1] [S2]",
        ),
        (
            "[S1, S99]",
            "[S1] [S99]",
        ),
        (
            "[S1-S3]",
            "[S1-S3]",
        ),
        (
            "[S1, invalid]",
            "[S1, invalid]",
        ),
        (
            "[S0, S1]",
            "[S0, S1]",
        ),
        (
            "[[S1, S2]]",
            "[[S1, S2]]",
        ),
        (
            "Revenue increased by 34% [S1, S2].",
            "Revenue increased by 34% [S1] [S2].",
        ),
        (
            "Cloud revenue grew [S1, S2]. "
            "Operating income increased [S3, S4].",
            "Cloud revenue grew [S1] [S2]. "
            "Operating income increased [S3] [S4].",
        ),
        (
            "An answer without citations.",
            "An answer without citations.",
        ),
        (
            "The available filing evidence is "
            "insufficient to answer this question reliably.",
            "The available filing evidence is "
            "insufficient to answer this question reliably.",
        ),
    ],
)
def test_normalize_citations(original, expected):

    assert normalize_citations(original) == expected


def test_normalization_is_idempotent():

    answer = "Revenue increased [S1, S2, S3]."

    normalized = normalize_citations(answer)

    assert normalize_citations(normalized) == normalized