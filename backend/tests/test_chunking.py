
import pytest

from rag.chunking.chunker import chunk_document

from rag.chunking.tokenizer import count_tokens

from rag.chunking.metadata import (
    generate_chunk_id,
    generate_content_hash,
)


def make_document(paragraphs):

    return {
        "document_id": "test_document",
        "paragraphs": paragraphs,
        "text": "\n\n".join(paragraphs),
    }


def test_empty_document():

    assert chunk_document(
        make_document([])
    ) == []


def test_short_document():

    document = make_document([
        "Revenue increased during the fiscal year."
    ])

    chunks = chunk_document(document)

    assert len(chunks) == 1
    assert chunks[0]["text"] == document["text"]


def test_oversized_paragraph():

    document = make_document([
        "Financial performance improved. " * 500
    ])

    chunks = chunk_document(document)

    assert len(chunks) > 1

    assert all(
        0 < count_tokens(chunk["text"]) <= 384
        for chunk in chunks
    )


def test_source_text_preserved():

    document = make_document([
        "Revenue increased by 15%. " * 100,
        "Operating margin declined. " * 100,
    ])

    for chunk in chunk_document(document):

        assert chunk["text"] == document["text"][
            chunk["start_char"]:chunk["end_char"]
        ]


def test_token_coverage():

    document = make_document([
        "Financial risk increased. " * 500
    ])

    chunks = chunk_document(document)

    assert chunks[0]["start_token"] == 0

    assert chunks[-1]["end_token"] == count_tokens(
        document["text"]
    )

    for previous, current in zip(
        chunks, chunks[1:]
    ):

        assert (
            previous["start_token"]
            < current["start_token"]
            <= previous["end_token"]
        )


def test_deterministic_chunks():

    document = make_document([
        "Cash flow remained positive. " * 200
    ])

    assert (
        chunk_document(document)
        == chunk_document(document)
    )


def test_deterministic_chunk_id():

    document = make_document([
        "Revenue increased."
    ])

    chunk = chunk_document(document)[0]

    assert generate_chunk_id(
        document["document_id"], chunk
    ) == generate_chunk_id(
        document["document_id"], chunk
    )


def test_content_hash_changes():

    assert generate_content_hash(
        "Revenue increased."
    ) != generate_content_hash(
        "Revenue decreased."
    )


def test_invalid_overlap():

    document = make_document(["Revenue increased."])

    with pytest.raises(ValueError):

        chunk_document(
            document,
            max_tokens=384,
            overlap_tokens=384,
        )


def test_inconsistent_document():

    document = make_document(["Original text."])

    document["text"] = "Modified text."

    with pytest.raises(ValueError):

        chunk_document(document)
