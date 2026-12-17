import pytest

from rag.evaluation.metrics import (
    precision_at_k,
    recall_at_k,
    reciprocal_rank_at_k,
    dcg_at_k,
    ndcg_at_k,
    evaluate_ranking,
)


def test_precision_perfect():
    assert precision_at_k([2, 1, 2, 1, 2]) == 1.0


def test_precision_partial():
    assert precision_at_k([2, 0, 1, 0, 2]) == 0.6


def test_precision_no_results():
    assert precision_at_k([]) == 0.0


def test_precision_fewer_results():
    assert precision_at_k([2, 1]) == 0.4


def test_recall_perfect():
    assert recall_at_k([2, 1, 0, 0, 0], 2) == 1.0


def test_recall_partial():
    assert recall_at_k([2, 1, 0, 0, 0], 4) == 0.5


def test_recall_no_relevant_passages():
    assert recall_at_k([0, 0, 0], 0) is None


def test_reciprocal_rank_first():
    assert reciprocal_rank_at_k([2, 0, 1]) == 1.0


def test_reciprocal_rank_third():
    assert reciprocal_rank_at_k(
        [0, 0, 2]
    ) == pytest.approx(1 / 3)


def test_reciprocal_rank_no_relevant():
    assert reciprocal_rank_at_k([0, 0, 0]) == 0.0


def test_dcg_perfect_single_result():
    assert dcg_at_k([2]) == 3.0


def test_ndcg_perfect_ranking():
    assert ndcg_at_k(
        [2, 2, 1, 1, 0],
        [0, 1, 2, 1, 2],
    ) == pytest.approx(1.0)


def test_ndcg_poor_ranking():

    score = ndcg_at_k(
        [0, 1, 2],
        [2, 1, 0],
    )

    assert 0 < score < 1


def test_ndcg_no_relevant_passages():
    assert ndcg_at_k(
        [0, 0],
        [0, 0],
    ) is None


def test_invalid_grade():

    with pytest.raises(ValueError):
        precision_at_k([2, 5, 1])


def test_invalid_k():

    with pytest.raises(ValueError):
        precision_at_k([2, 1], k=0)


def test_complete_evaluation():

    result = evaluate_ranking(
        retrieved_grades=[2, 1, 0, 0, 0],
        all_known_grades=[2, 1, 2, 1, 0, 0, 0],
        k=5,
    )

    assert result["precision_at_k"] == 0.4
    assert result["recall_at_k"] == 0.5
    assert result["reciprocal_rank"] == 1.0
    assert 0 < result["ndcg_at_k"] < 1