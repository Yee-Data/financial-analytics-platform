import math


VALID_GRADES = {0, 1, 2}
RELEVANCE_THRESHOLD = 1


def validate_inputs(grades, k):

    if k <= 0:
        raise ValueError("k must be positive")

    if any(grade not in VALID_GRADES for grade in grades):
        raise ValueError("Invalid relevance grade")


def precision_at_k(grades, k=5):

    validate_inputs(grades, k)

    relevant_count = sum(
        grade >= RELEVANCE_THRESHOLD
        for grade in grades[:k]
    )

    return relevant_count / k


def recall_at_k(grades, total_relevant, k=5):

    validate_inputs(grades, k)

    if total_relevant < 0:
        raise ValueError("Invalid relevant passage count")

    relevant_count = sum(
        grade >= RELEVANCE_THRESHOLD
        for grade in grades[:k]
    )

    if relevant_count > total_relevant:
        raise ValueError(
            "Retrieved relevant count exceeds total"
        )

    if total_relevant == 0:
        return None

    return relevant_count / total_relevant


def reciprocal_rank_at_k(grades, k=5):

    validate_inputs(grades, k)

    for rank, grade in enumerate(grades[:k], start=1):

        if grade >= RELEVANCE_THRESHOLD:
            return 1.0 / rank

    return 0.0


def dcg_at_k(grades, k=5):

    validate_inputs(grades, k)

    return sum(
        (2 ** grade - 1) / math.log2(rank + 1)
        for rank, grade in enumerate(
            grades[:k],
            start=1,
        )
    )


def ndcg_at_k(grades, all_known_grades, k=5):

    validate_inputs(grades, k)
    validate_inputs(all_known_grades, k)

    actual_dcg = dcg_at_k(grades, k)

    ideal_grades = sorted(
        all_known_grades,
        reverse=True,
    )

    ideal_dcg = dcg_at_k(ideal_grades, k)

    if ideal_dcg == 0:
        return None

    if actual_dcg > ideal_dcg + 1e-9:
        raise ValueError(
            "Actual DCG exceeds ideal DCG"
        )

    return actual_dcg / ideal_dcg


def evaluate_ranking(
    retrieved_grades,
    all_known_grades,
    k=5,
):

    validate_inputs(retrieved_grades, k)
    validate_inputs(all_known_grades, k)

    total_relevant = sum(
        grade >= RELEVANCE_THRESHOLD
        for grade in all_known_grades
    )

    return {
        "precision_at_k": precision_at_k(
            retrieved_grades, k
        ),
        "recall_at_k": recall_at_k(
            retrieved_grades,
            total_relevant,
            k,
        ),
        "reciprocal_rank": reciprocal_rank_at_k(
            retrieved_grades, k
        ),
        "ndcg_at_k": ndcg_at_k(
            retrieved_grades,
            all_known_grades,
            k,
        ),
    }