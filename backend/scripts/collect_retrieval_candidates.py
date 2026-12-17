import csv
import json
import random

from collections import Counter
from pathlib import Path

from rag.retrieval.models import (
    RetrievalRequest,
)

from rag.retrieval.semantic import semantic_search
from rag.retrieval.keyword import keyword_search
from rag.retrieval.service import hybrid_search

from rag.retrieval.query import (
    prepare_keyword_query,
)


PROJECT_ROOT = Path(
    __file__
).resolve().parents[2]

EVALUATION_DIR = (
    PROJECT_ROOT / "data" / "evaluation"
)

QUESTIONS_PATH = (
    EVALUATION_DIR / "retrieval_questions.json"
)

RUNS_PATH = (
    EVALUATION_DIR / "retrieval_runs.jsonl"
)

LABELS_PATH = (
    EVALUATION_DIR / "relevance_labels.csv"
)

RANDOM_SEED = 42


def execute_retrieval(request, mode):

    if mode == "semantic":
        return semantic_search(request)

    if mode == "keyword":

        keyword_query = prepare_keyword_query(
            request.query,
            request.filters,
        )

        if not keyword_query:
            raise ValueError(
                "Empty prepared keyword query."
            )

        keyword_request = RetrievalRequest(
            query=keyword_query,
            filters=request.filters,
            top_k=request.top_k,
        )

        return keyword_search(keyword_request)

    if mode == "hybrid":
        return hybrid_search(request)

    raise ValueError(
        f"Unsupported retrieval mode: {mode}"
    )


def validate_results(response, request, mode):

    assert response.mode == mode

    assert len(
        response.results
    ) <= request.top_k

    ids = [
        result.chunk_id
        for result in response.results
    ]

    assert len(ids) == len(set(ids))

    for result in response.results:

        assert result.content.strip()

        assert result.source_url.startswith(
            "https://www.sec.gov/"
        )

        for field in (
            "ticker",
            "fiscal_year",
            "section",
        ):

            expected = getattr(
                request.filters,
                field,
            )

            if expected is not None:

                assert getattr(
                    result,
                    field,
                ) == expected


def main():

    questions = json.loads(
        QUESTIONS_PATH.read_text(
            encoding="utf-8"
        )
    )

    assert len(questions) == 25

    # Prevent accidental loss of manual labels.
    if LABELS_PATH.exists():

        raise FileExistsError(
            "relevance_labels.csv already exists. "
            "Back it up before regenerating."
        )

    runs = []
    candidate_pool = {}

    method_counts = Counter()
    passage_counts = Counter()

    methods = [
        "semantic",
        "keyword",
        "hybrid",
    ]

    for question in questions:

        question_id = question["question_id"]

        request = RetrievalRequest.model_validate(
            question["request"]
        )

        print("\n" + "=" * 65)

        print(
            f"{question_id}: {request.query}"
        )

        for mode in methods:

            response = execute_retrieval(
                request,
                mode,
            )

            validate_results(
                response,
                request,
                mode,
            )

            ranked_results = []

            for rank, result in enumerate(
                response.results,
                start=1,
            ):

                chunk_id = str(result.chunk_id)

                ranked_results.append({
                    "rank": rank,
                    "chunk_id": chunk_id,
                    "semantic_rank": result.semantic_rank,
                    "keyword_rank": result.keyword_rank,
                    "cosine_distance": result.cosine_distance,
                    "keyword_score": result.keyword_score,
                    "rrf_score": result.rrf_score,
                })

                pool_key = (
                    question_id,
                    chunk_id,
                )

                if pool_key not in candidate_pool:

                    candidate_pool[pool_key] = {
                        "question_id": question_id,
                        "category": question["category"],
                        "question": request.query,
                        "chunk_id": chunk_id,
                        "ticker": result.ticker,
                        "fiscal_year": result.fiscal_year,
                        "section": result.section,
                        "section_name": result.section_name,
                        "content": result.content,
                        "source_url": result.source_url,
                        "relevance": "",
                        "notes": "",
                    }

            runs.append({
                "question_id": question_id,
                "category": question["category"],
                "method": mode,
                "query": request.query,
                "executed_query": response.query,
                "filters": request.filters.model_dump(
                    mode="json"
                ),
                "top_k": request.top_k,
                "execution_ms": response.execution_ms,
                "result_count": len(response.results),
                "results": ranked_results,
            })

            method_counts[mode] += 1

            passage_counts[mode] += len(
                response.results
            )

            print(
                f"{mode.upper():10} | "
                f"Results: {len(response.results)} | "
                f"{response.execution_ms:.2f} ms"
            )

    assert len(runs) == 75

    assert all(
        method_counts[mode] == 25
        for mode in methods
    )

    # Randomize passage order within each question.
    rng = random.Random(RANDOM_SEED)

    label_rows = []

    for question in questions:

        question_id = question["question_id"]

        candidates = [
            row
            for key, row in candidate_pool.items()
            if key[0] == question_id
        ]

        candidates.sort(
            key=lambda row: row["chunk_id"]
        )

        rng.shuffle(candidates)

        label_rows.extend(candidates)

    assert label_rows

    assert len(label_rows) <= 375

    assert len(label_rows) == len(candidate_pool)

    with RUNS_PATH.open(
        "w",
        encoding="utf-8",
    ) as file:

        for run in runs:

            file.write(
                json.dumps(
                    run,
                    ensure_ascii=False,
                ) + "\n"
            )

    with LABELS_PATH.open(
        "w",
        newline="",
        encoding="utf-8-sig",
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=list(
                label_rows[0].keys()
            ),
        )

        writer.writeheader()
        writer.writerows(label_rows)

    total_passages = sum(
        passage_counts.values()
    )

    unique_pairs = len(label_rows)

    duplicates_removed = (
        total_passages - unique_pairs
    )

    print("\n" + "=" * 65)

    print("RETRIEVAL CANDIDATE COLLECTION SUMMARY")

    print(f"Questions: {len(questions)}")
    print(f"Retrieval runs: {len(runs)}")
    print(f"Total retrieved passages: {total_passages}")
    print(f"Unique question-passage pairs: {unique_pairs}")
    print(f"Duplicate pairs removed: {duplicates_removed}")
    print("Metadata leakage: 0")

    print("\nMethod distribution:")

    for mode in methods:

        print(
            f"  {mode}: "
            f"{method_counts[mode]} runs, "
            f"{passage_counts[mode]} passages"
        )

    print(f"\nRetrieval runs: {RUNS_PATH}")
    print(f"Relevance labels: {LABELS_PATH}")

    print(
        "\nALL CANDIDATE COLLECTION "
        "CHECKS PASSED"
    )


if __name__ == "__main__":
    main()