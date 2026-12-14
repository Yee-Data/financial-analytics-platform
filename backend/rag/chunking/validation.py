
import json

from collections import Counter, defaultdict

from rag.config import (
    CHUNK_MAX_TOKENS,
    MODEL_MAX_TOKENS,
)

from rag.chunking.tokenizer import (
    count_tokens,
    get_tokenizer,
)

from rag.chunking.chunker import chunk_document

from rag.chunking.metadata import (
    generate_content_hash,
    generate_chunk_id,
    enrich_document_chunks,
)


def validate_chunks(document_dir, chunks_path):

    results = []

    def check(check_id, entity, condition, message):

        results.append({
            "check_id": check_id,
            "entity": entity,
            "status": "PASS" if condition else "FAIL",
            "message": message,
        })

    documents = {}

    for path in sorted(document_dir.glob("*.json")):

        document = json.loads(
            path.read_text(encoding="utf-8")
        )

        doc_id = document["document_id"]

        if doc_id in documents:
            raise ValueError(
                f"Duplicate document: {doc_id}"
            )

        documents[doc_id] = document

    with chunks_path.open(
        encoding="utf-8"
    ) as file:

        chunks = [
            json.loads(line)
            for line in file
            if line.strip()
        ]

    grouped = defaultdict(list)

    for chunk in chunks:

        grouped[chunk["document_id"]].append(chunk)

    check(
        "CQ01", "DATASET",
        len(documents) == 100
        and set(grouped) == set(documents),
        "Complete document coverage"
    )

    ids = [
        chunk["chunk_id"]
        for chunk in chunks
    ]

    check(
        "CQ02", "DATASET",
        len(ids) == len(set(ids)),
        "Unique chunk identifiers"
    )

    tokenizer = get_tokenizer()

    metadata_fields = [
        "document_id",
        "ticker",
        "cik",
        "fiscal_year",
        "form",
        "section",
        "section_name",
        "section_title",
        "accession_number",
        "filing_date",
        "report_date",
        "source_url",
        "local_path",
    ]

    for chunk in chunks:

        chunk_id = chunk["chunk_id"]

        document = documents.get(
            chunk["document_id"]
        )

        text = chunk["text"]

        actual_tokens = count_tokens(text)

        check(
            "CQ03", chunk_id,
            bool(text.strip())
            and 0 < actual_tokens <= CHUNK_MAX_TOKENS,
            "Valid chunk size"
        )

        check(
            "CQ04", chunk_id,
            actual_tokens == chunk["token_count"],
            "Token count accuracy"
        )

        check(
            "CQ05", chunk_id,
            generate_content_hash(text)
            == chunk["content_hash"],
            "Content hash integrity"
        )

        check(
            "CQ06", chunk_id,
            document is not None
            and 0 <= chunk["start_char"]
            < chunk["end_char"]
            <= len(document["text"])
            and text == document["text"][
                chunk["start_char"]:chunk["end_char"]
            ]
            and len(text) == chunk["character_count"],
            "Source text and character offsets"
        )

        check(
            "CQ07", chunk_id,
            document is not None
            and all(
                chunk[field] == document[field]
                for field in metadata_fields
            ),
            "Metadata consistency"
        )

        check(
            "CQ10", chunk_id,
            generate_chunk_id(
                chunk["document_id"],
                chunk,
            ) == chunk_id,
            "Deterministic chunk ID"
        )

        model_tokens = tokenizer.encode(
            text,
            add_special_tokens=True,
            truncation=False,
            verbose=False,
        )

        check(
            "CQ11", chunk_id,
            len(model_tokens) <= MODEL_MAX_TOKENS,
            "Embedding model capacity"
        )

    for doc_id, document in documents.items():

        items = sorted(
            grouped.get(doc_id, []),
            key=lambda chunk: chunk["chunk_index"],
        )

        check(
            "CQ08", doc_id,
            bool(items)
            and [
                item["chunk_index"]
                for item in items
            ] == list(range(len(items))),
            "Sequential chunk indices"
        )

        total_tokens = count_tokens(
            document["text"]
        )

        coverage = (
            bool(items)
            and items[0]["start_token"] == 0
            and items[-1]["end_token"] == total_tokens
            and all(
                0 <= item["start_token"]
                < item["end_token"]
                <= total_tokens
                for item in items
            )
        )

        if coverage:

            for previous, current in zip(
                items, items[1:]
            ):

                if not (
                    previous["start_token"]
                    < current["start_token"]
                    <= previous["end_token"]
                    and current["end_token"]
                    > previous["end_token"]
                ):

                    coverage = False
                    break

        check(
            "CQ09", doc_id,
            coverage,
            "Complete token coverage"
        )

        regenerated = enrich_document_chunks(
            document,
            chunk_document(document),
        )

        check(
            "CQ12", doc_id,
            regenerated == items,
            "Reproducible chunk generation"
        )

    return results, chunks
