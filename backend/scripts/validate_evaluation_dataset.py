import json

from collections import Counter
from pathlib import Path

from rag.evaluation.relevance_questions import (
    build_evaluation_questions,
)

from rag.retrieval.models import (
    RetrievalRequest,
)


PROJECT_ROOT = Path(
    __file__
).resolve().parents[2]

OUTPUT_PATH = (
    PROJECT_ROOT
    / "data"
    / "evaluation"
    / "retrieval_questions.json"
)


def main():

    questions = build_evaluation_questions()

    assert len(questions) == 25

    ids = [
        row["question_id"]
        for row in questions
    ]

    assert len(set(ids)) == 25

    query_texts = [
        row["request"]["query"]
        for row in questions
    ]

    assert len(set(query_texts)) == 25

    categories = Counter(
        row["category"]
        for row in questions
    )

    assert len(categories) == 5

    assert all(
        count == 5
        for count in categories.values()
    )

    companies = Counter()

    for row in questions:

        request = RetrievalRequest.model_validate(
            row["request"]
        )

        assert request.filters.ticker in {
            "AAPL",
            "MSFT",
            "NVDA",
            "AMZN",
            "GOOGL",
        }

        assert request.filters.fiscal_year == 2025

        assert request.filters.section is None

        assert request.top_k == 5

        companies[
            request.filters.ticker
        ] += 1

    assert len(companies) == 5

    assert all(
        count == 5
        for count in companies.values()
    )

    OUTPUT_PATH.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    OUTPUT_PATH.write_text(
        json.dumps(
            questions,
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    print("=" * 65)
    print("RETRIEVAL EVALUATION DATASET")

    print(f"Total questions: {len(questions)}")
    print(f"Unique questions: {len(set(query_texts))}")
    print(f"Unique IDs: {len(set(ids))}")
    print("Fiscal year: 2025")
    print("Top K: 5")

    print("\nCategory distribution:")

    for category, count in categories.items():
        print(f"  {category}: {count}")

    print("\nCompany distribution:")

    for company, count in sorted(
        companies.items()
    ):
        print(f"  {company}: {count}")

    print(f"\nOutput: {OUTPUT_PATH}")

    print(
        "\nALL EVALUATION DATASET "
        "CHECKS PASSED"
    )


if __name__ == "__main__":
    main()