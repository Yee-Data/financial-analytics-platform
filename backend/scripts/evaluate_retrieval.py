import csv
import json
import math

from collections import defaultdict
from pathlib import Path
from statistics import mean, median

from rag.evaluation.metrics import evaluate_ranking


ROOT = Path(__file__).resolve().parents[2]

EVALUATION_DIR = ROOT / "data" / "evaluation"

LABELS_PATH = EVALUATION_DIR / "relevance_labels.csv"
RUNS_PATH = EVALUATION_DIR / "retrieval_runs.jsonl"

DETAIL_PATH = EVALUATION_DIR / "retrieval_metrics.csv"
SUMMARY_PATH = EVALUATION_DIR / "retrieval_summary.csv"

METHODS = {"semantic", "keyword", "hybrid"}
TOP_K = 5


def load_relevance_labels():

    labels = {}
    question_grades = defaultdict(list)
    categories = {}

    with LABELS_PATH.open(
        encoding="utf-8-sig",
        newline="",
    ) as file:

        reader = csv.DictReader(file)

        for row in reader:

            question_id = row["question_id"]
            chunk_id = row["chunk_id"]

            key = (question_id, chunk_id)

            if key in labels:
                raise ValueError(
                    f"Duplicate relevance label: {key}"
                )

            grade = int(row["relevance"])

            if grade not in {0, 1, 2}:
                raise ValueError(
                    f"Invalid relevance grade: {grade}"
                )

            if (
                question_id in categories
                and categories[question_id]
                != row["category"]
            ):
                raise ValueError(
                    f"Inconsistent category: {question_id}"
                )

            labels[key] = grade
            question_grades[question_id].append(grade)
            categories[question_id] = row["category"]

    return labels, question_grades, categories


def load_retrieval_runs():

    with RUNS_PATH.open(encoding="utf-8-sig") as file:

        return [
            json.loads(line)
            for line in file
            if line.strip()
        ]


def validate_dataset(
    runs,
    labels,
    question_grades,
    categories,
):

    if len(runs) != 75:
        raise ValueError("Expected 75 retrieval runs")

    if len(question_grades) != 25:
        raise ValueError("Expected 25 questions")

    if len(labels) != 227:
        raise ValueError("Expected 227 relevance labels")

    observed_runs = set()
    observed_pairs = set()

    for run in runs:

        question_id = run["question_id"]
        method = run["method"]

        if question_id not in question_grades:
            raise ValueError(
                f"Unknown question: {question_id}"
            )

        if run["category"] != categories[question_id]:
            raise ValueError("Category mismatch")

        if method not in METHODS:
            raise ValueError(
                f"Unknown retrieval method: {method}"
            )

        run_key = (question_id, method)

        if run_key in observed_runs:
            raise ValueError(
                f"Duplicate retrieval run: {run_key}"
            )

        observed_runs.add(run_key)

        results = run["results"]

        if run["top_k"] != TOP_K:
            raise ValueError("Unexpected top_k")

        if run["result_count"] != len(results):
            raise ValueError("Result count mismatch")

        if len(results) > TOP_K:
            raise ValueError("Too many results")

        execution_ms = float(run["execution_ms"])

        if (
            not math.isfinite(execution_ms)
            or execution_ms < 0
        ):
            raise ValueError("Invalid execution time")

        ranks = [result["rank"] for result in results]

        if ranks != list(range(1, len(results) + 1)):
            raise ValueError("Invalid result ranks")

        chunk_ids = [
            result["chunk_id"]
            for result in results
        ]

        if len(chunk_ids) != len(set(chunk_ids)):
            raise ValueError(
                "Duplicate chunks in retrieval run"
            )

        for result in results:

            key = (
                question_id,
                result["chunk_id"],
            )

            if key not in labels:
                raise ValueError(
                    f"Missing relevance label: {key}"
                )

            observed_pairs.add(key)

    expected_runs = {
        (question_id, method)
        for question_id in question_grades
        for method in METHODS
    }

    if observed_runs != expected_runs:
        raise ValueError(
            "Incomplete method coverage"
        )

    if observed_pairs != set(labels):
        raise ValueError(
            "Candidate and relevance pool mismatch"
        )

    print("Evaluation dataset validation: PASSED")


def evaluate_runs(
    runs,
    labels,
    question_grades,
):

    records = []

    for run in runs:

        question_id = run["question_id"]

        retrieved_grades = [
            labels[
                (
                    question_id,
                    result["chunk_id"],
                )
            ]
            for result in run["results"]
        ]

        metrics = evaluate_ranking(
            retrieved_grades=retrieved_grades,
            all_known_grades=question_grades[question_id],
            k=TOP_K,
        )

        records.append({
            "question_id": question_id,
            "category": run["category"],
            "method": run["method"],
            "result_count": run["result_count"],
            "precision_at_5": metrics["precision_at_k"],
            "recall_at_5": metrics["recall_at_k"],
            "reciprocal_rank": metrics["reciprocal_rank"],
            "ndcg_at_5": metrics["ndcg_at_k"],
            "execution_ms": run["execution_ms"],
        })

    return records


def safe_mean(values):

    valid_values = [
        value
        for value in values
        if value is not None
    ]

    return mean(valid_values) if valid_values else None


def summarize_results(records):

    groups = defaultdict(list)

    for record in records:
        groups[record["method"]].append(record)

    summary = []

    for method, rows in sorted(groups.items()):

        summary.append({
            "method": method,
            "questions": len(rows),

            "mean_precision_at_5": mean(
                row["precision_at_5"]
                for row in rows
            ),

            "mean_recall_at_5": safe_mean(
                row["recall_at_5"]
                for row in rows
            ),

            "mrr_at_5": mean(
                row["reciprocal_rank"]
                for row in rows
            ),

            "mean_ndcg_at_5": safe_mean(
                row["ndcg_at_5"]
                for row in rows
            ),

            "median_execution_ms": median(
                row["execution_ms"]
                for row in rows
            ),

            "mean_execution_ms": mean(
                row["execution_ms"]
                for row in rows
            ),

            "empty_result_runs": sum(
                row["result_count"] == 0
                for row in rows
            ),

            "recall_evaluable_questions": sum(
                row["recall_at_5"] is not None
                for row in rows
            ),

            "ndcg_evaluable_questions": sum(
                row["ndcg_at_5"] is not None
                for row in rows
            ),
        })

    return summary


def write_csv(path, records):

    with path.open(
        "w",
        newline="",
        encoding="utf-8",
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=list(records[0].keys()),
        )

        writer.writeheader()
        writer.writerows(records)


def format_metric(value):

    if value is None:
        return "N/A"

    return f"{value:.4f}"


def main():

    print("=" * 70)
    print("FINANCIAL RAG RETRIEVAL EVALUATION")
    print("=" * 70)

    labels, question_grades, categories = (
        load_relevance_labels()
    )

    runs = load_retrieval_runs()

    print(f"Questions: {len(question_grades)}")
    print(f"Labels: {len(labels)}")
    print(f"Retrieval runs: {len(runs)}")
    print()

    validate_dataset(
        runs,
        labels,
        question_grades,
        categories,
    )

    records = evaluate_runs(
        runs,
        labels,
        question_grades,
    )

    summary = summarize_results(records)

    write_csv(DETAIL_PATH, records)
    write_csv(SUMMARY_PATH, summary)

    print()
    print("=" * 70)
    print("RETRIEVAL STRATEGY COMPARISON")
    print("=" * 70)

    for row in summary:

        print()
        print(f"Method: {row['method'].upper()}")
        print(f"Questions: {row['questions']}")

        for title, field in [
            ("Precision@5", "mean_precision_at_5"),
            ("Recall@5", "mean_recall_at_5"),
            ("MRR@5", "mrr_at_5"),
            ("nDCG@5", "mean_ndcg_at_5"),
        ]:

            print(
                f"{title}: "
                f"{format_metric(row[field])}"
            )

        print(
            "Median latency: "
            f"{row['median_execution_ms']:.2f} ms"
        )

        print(
            "Mean latency: "
            f"{row['mean_execution_ms']:.2f} ms"
        )

        print(
            "Empty result runs: "
            f"{row['empty_result_runs']}"
        )

    print()
    print("=" * 70)
    print("GENERATED REPORTS")
    print("=" * 70)

    print(DETAIL_PATH)
    print(SUMMARY_PATH)

    print()
    print("RETRIEVAL EVALUATION COMPLETE")


if __name__ == "__main__":
    main()