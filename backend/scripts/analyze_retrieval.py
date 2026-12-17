import csv
import math

from collections import defaultdict
from pathlib import Path
from statistics import mean, median


ROOT = Path(__file__).resolve().parents[2]

EVALUATION_DIR = ROOT / "data" / "evaluation"

INPUT_PATH = EVALUATION_DIR / "retrieval_metrics.csv"

OUTPUT_PATH = (
    EVALUATION_DIR / "retrieval_category_summary.csv"
)


def load_metrics():

    with INPUT_PATH.open(
        encoding="utf-8-sig",
        newline="",
    ) as file:

        return list(csv.DictReader(file))


def analyze_categories(records):

    groups = defaultdict(list)

    for record in records:

        key = (
            record["category"],
            record["method"],
        )

        groups[key].append(record)

    summary = []

    for (category, method), rows in sorted(
        groups.items()
    ):

        summary.append({
            "category": category,
            "method": method,
            "questions": len(rows),

            "precision_at_5": mean(
                float(row["precision_at_5"])
                for row in rows
            ),

            "recall_at_5": mean(
                float(row["recall_at_5"])
                for row in rows
            ),

            "mrr_at_5": mean(
                float(row["reciprocal_rank"])
                for row in rows
            ),

            "ndcg_at_5": mean(
                float(row["ndcg_at_5"])
                for row in rows
            ),

            "median_execution_ms": median(
                float(row["execution_ms"])
                for row in rows
            ),
        })

    return summary


def compare_hybrid_semantic(records):

    comparisons = defaultdict(dict)

    for row in records:

        comparisons[row["question_id"]][
            row["method"]
        ] = float(row["ndcg_at_5"])

    wins = 0
    ties = 0
    losses = 0
    differences = []

    for question_id, scores in comparisons.items():

        hybrid = scores["hybrid"]
        semantic = scores["semantic"]

        difference = hybrid - semantic
        differences.append(difference)

        if math.isclose(
            hybrid,
            semantic,
            abs_tol=1e-9,
        ):
            ties += 1

        elif hybrid > semantic:
            wins += 1

        else:
            losses += 1

    print()
    print("=" * 70)
    print("HYBRID VS SEMANTIC: PAIRED COMPARISON")
    print("=" * 70)

    print(f"Questions: {len(comparisons)}")
    print(f"Hybrid wins: {wins}")
    print(f"Ties: {ties}")
    print(f"Hybrid losses: {losses}")

    print(
        "Mean nDCG difference: "
        f"{mean(differences):+.4f}"
    )


def main():

    records = load_metrics()

    if len(records) != 75:
        raise ValueError("Expected 75 evaluation records")

    summary = analyze_categories(records)

    print("=" * 70)
    print("CATEGORY-WISE RETRIEVAL PERFORMANCE")
    print("=" * 70)

    for row in summary:

        print(
            f"{row['category']:25} | "
            f"{row['method']:10} | "
            f"nDCG: {row['ndcg_at_5']:.4f} | "
            f"Recall: {row['recall_at_5']:.4f} | "
            f"Latency: "
            f"{row['median_execution_ms']:.2f} ms"
        )

    with OUTPUT_PATH.open(
        "w",
        encoding="utf-8",
        newline="",
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=list(summary[0].keys()),
        )

        writer.writeheader()
        writer.writerows(summary)

    compare_hybrid_semantic(records)

    print()
    print(f"Report: {OUTPUT_PATH}")
    print("CATEGORY ANALYSIS COMPLETE")


if __name__ == "__main__":
    main()