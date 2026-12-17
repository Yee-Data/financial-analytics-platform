import csv
import json
import math

from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path
from statistics import median

from rag.retrieval.models import RetrievalRequest

from rag.generation.ollama_client import OllamaClient

from rag.generation.service import (
    ask_financial_question,
)


ROOT = Path(__file__).resolve().parents[2]

EVALUATION_DIR = ROOT / "data" / "evaluation"

QUESTIONS_PATH = (
    EVALUATION_DIR / "retrieval_questions.json"
)


def load_positive_questions():

    with QUESTIONS_PATH.open(
        encoding="utf-8-sig"
    ) as file:

        questions = json.load(file)

    if len(questions) != 25:
        raise ValueError("Expected 25 questions")

    question_ids = [
        question["question_id"]
        for question in questions
    ]

    if len(question_ids) != len(set(question_ids)):
        raise ValueError("Duplicate question IDs")

    for question in questions:

        question["expected_status"] = "PASSED"

    return questions


def build_negative_questions():

    cases = [
        ("NEG001", "TSLA", 2025),
        ("NEG002", "AAPL", 2020),
        ("NEG003", "NVDA", 2019),
        ("NEG004", "MSFT", 2026),
        ("NEG005", "GOOGL", 2020),
    ]

    questions = []

    for question_id, ticker, year in cases:

        questions.append({
            "question_id": question_id,

            "category": "out_of_corpus",

            "expected_status": "ABSTAINED",

            "request": {
                "query": (
                    f"What were the major revenue "
                    f"growth drivers for {ticker} "
                    f"in FY{year}?"
                ),

                "filters": {
                    "ticker": ticker,
                    "fiscal_year": year,
                    "section": None,
                },

                "top_k": 5,
            },
        })

    return questions


def evaluate_question(question, client):

    request = RetrievalRequest.model_validate(
        question["request"]
    )

    record = {
        "question_id": question["question_id"],
        "category": question["category"],
        "expected_status": question["expected_status"],
        "request": request.model_dump(mode="json"),
    }

    try:

        result = ask_financial_question(
            request=request,
            client=client,
        )

        matched = (
            result.status
            == question["expected_status"]
        )

        # For negative cases, confirm that no
        # evidence was retrieved and no LLM was called.

        if question["expected_status"] == "ABSTAINED":

            matched = (
                matched
                and result.retrieved_chunks == 0
                and result.model is None
            )

        record.update({
            "status": result.status,

            "expected_status_match": matched,

            "result": asdict(result),

            "error_type": None,
        })

    except Exception as error:

        # Continue benchmarking other questions
        # without exposing credentials in reports.

        record.update({
            "status": "ERROR",

            "expected_status_match": False,

            "result": None,

            "error_type": type(error).__name__,
        })

    return record


def create_metrics_rows(records):

    rows = []

    for record in records:

        result = record["result"] or {}

        quality = result.get("quality", {})

        citations = quality.get(
            "citation_validation", {}
        )

        numeric = quality.get(
            "numerical_validation", {}
        )

        filters = record["request"]["filters"]

        rows.append({
            "question_id": record["question_id"],

            "category": record["category"],

            "ticker": filters["ticker"],

            "fiscal_year": filters["fiscal_year"],

            "expected_status": record["expected_status"],

            "status": record["status"],

            "expected_status_match": (
                record["expected_status_match"]
            ),

            "citation_valid": citations.get("valid"),

            "numeric_status": numeric.get("status"),

            "numeric_checks": numeric.get("total_checks"),

            "numeric_passed": numeric.get("passed_checks"),

            "numeric_failed": numeric.get("failed_checks"),

            "retrieved_chunks": result.get("retrieved_chunks"),

            "included_sources": result.get("included_sources"),

            "omitted_chunks": result.get("omitted_chunks"),

            "retrieval_ms": result.get("retrieval_ms"),

            "generation_ms": result.get("generation_ms"),

            "total_ms": result.get("total_ms"),

            "prompt_tokens": result.get("prompt_tokens"),

            "completion_tokens": result.get("completion_tokens"),

            "error_type": record["error_type"],
        })

    return rows


def calculate_rate(numerator, denominator):

    if denominator == 0:
        return None

    return numerator / denominator


def summarize(records):

    positive = [
        row for row in records
        if row["expected_status"] == "PASSED"
    ]

    negative = [
        row for row in records
        if row["expected_status"] == "ABSTAINED"
    ]

    generated_answers = [
        row["result"]
        for row in records
        if row["result"] is not None
        and row["result"]["model"] is not None
        and row["status"] != "ABSTAINED"
    ]

    numeric_checks = sum(
        result["quality"]["numerical_validation"][
            "total_checks"
        ]
        for result in generated_answers
    )

    numeric_passed = sum(
        result["quality"]["numerical_validation"][
            "passed_checks"
        ]
        for result in generated_answers
    )

    positive_latencies = sorted(
        row["result"]["total_ms"]
        for row in positive
        if row["result"] is not None
    )

    return {
        "total_questions": len(records),

        "positive_questions": len(positive),

        "negative_questions": len(negative),

        "approved_answers": sum(
            row["status"] == "PASSED"
            for row in records
        ),

        "blocked_answers": sum(
            row["status"] == "FAILED"
            for row in records
        ),

        "abstentions": sum(
            row["status"] == "ABSTAINED"
            for row in records
        ),

        "execution_errors": sum(
            row["status"] == "ERROR"
            for row in records
        ),

        "positive_gate_pass_rate": calculate_rate(
            sum(
                row["status"] == "PASSED"
                for row in positive
            ),
            len(positive),
        ),

        "negative_abstention_accuracy": calculate_rate(
            sum(
                row["expected_status_match"]
                for row in negative
            ),
            len(negative),
        ),

        "citation_evaluable_answers": len(
            generated_answers
        ),

        "citation_validity_rate": calculate_rate(
            sum(
                result["quality"][
                    "citation_validation"
                ]["valid"]
                for result in generated_answers
            ),
            len(generated_answers),
        ),

        "numeric_checks": numeric_checks,

        "numeric_passed": numeric_passed,

        "numeric_grounding_rate": calculate_rate(
            numeric_passed,
            numeric_checks,
        ),

        "positive_latency_samples": len(
            positive_latencies
        ),

        "median_positive_latency_ms": (
            median(positive_latencies)
            if positive_latencies else None
        ),

        "p95_positive_latency_ms": (
            positive_latencies[
                math.ceil(
                    0.95 * len(positive_latencies)
                ) - 1
            ]
            if positive_latencies else None
        ),
    }


def main():

    questions = (
        load_positive_questions()
        + build_negative_questions()
    )

    run_id = datetime.now(
        timezone.utc
    ).strftime("%Y%m%dT%H%M%S%fZ")

    output_dir = (
        EVALUATION_DIR
        / "answer_runs"
        / run_id
    )

    output_dir.mkdir(
        parents=True,
        exist_ok=False,
    )

    results_path = (
        output_dir / "answer_results.jsonl"
    )

    metrics_path = (
        output_dir / "answer_metrics.csv"
    )

    summary_path = (
        output_dir / "answer_summary.json"
    )

    client = OllamaClient()

    records = []

    print("=" * 70)
    print("FINANCIAL AI ANSWER BENCHMARK")
    print("=" * 70)

    print(f"Total questions: {len(questions)}")
    print(f"Output directory: {output_dir}")
    print()

    with results_path.open(
        "w", encoding="utf-8"
    ) as file:

        for index, question in enumerate(
            questions, start=1
        ):

            record = evaluate_question(
                question,
                client,
            )

            records.append(record)

            file.write(
                json.dumps(
                    record,
                    ensure_ascii=False,
                ) + "\n"
            )

            file.flush()

            result = record["result"] or {}

            latency = result.get("total_ms")

            latency_text = (
                f"{latency / 1000:.2f}s"
                if latency is not None
                else record["error_type"]
            )

            print(
                f"[{index:02}/{len(questions)}] "
                f"{record['question_id']} | "
                f"{record['status']} | "
                f"{latency_text}",
                flush=True,
            )

    metrics_rows = create_metrics_rows(records)

    with metrics_path.open(
        "w",
        encoding="utf-8",
        newline="",
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=list(metrics_rows[0].keys()),
        )

        writer.writeheader()
        writer.writerows(metrics_rows)

    summary = summarize(records)

    summary_path.write_text(
        json.dumps(summary, indent=4),
        encoding="utf-8",
    )

    print()
    print("=" * 70)
    print("ANSWER QUALITY BENCHMARK SUMMARY")
    print("=" * 70)

    print(json.dumps(summary, indent=4))

    print()
    print(f"Results: {results_path}")
    print(f"Metrics: {metrics_path}")
    print(f"Summary: {summary_path}")

    print()
    print("FINANCIAL ANSWER BENCHMARK COMPLETE")


if __name__ == "__main__":
    main()