import hashlib
import json
from pathlib import Path

import numpy as np

from rag.config import (
    EMBEDDING_MODEL,
    EMBEDDING_DIMENSIONS,
    EMBEDDING_VERSION,
    CHUNK_MAX_TOKENS,
)


PROJECT_ROOT = Path(__file__).resolve().parents[3]

PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"

DOCUMENT_DIR = PROCESSED_DIR / "documents"

CHUNKS_PATH = (
    PROCESSED_DIR
    / "chunks"
    / "financial_chunks.jsonl"
)

EMBEDDING_DIR = PROCESSED_DIR / "embeddings"


def require(condition, message):

    if not condition:
        raise ValueError(message)


def file_hash(path):

    digest = hashlib.sha256()

    with path.open("rb") as file:

        for block in iter(
            lambda: file.read(1024 * 1024),
            b"",
        ):
            digest.update(block)

    return digest.hexdigest()


def content_hash(content):

    return hashlib.sha256(
        content.encode("utf-8")
    ).hexdigest()


def read_json(path):

    with path.open(
        "r",
        encoding="utf-8",
    ) as file:

        return json.load(file)


def read_jsonl(path):

    with path.open(
        "r",
        encoding="utf-8",
    ) as file:

        return [
            json.loads(line)
            for line in file
            if line.strip()
        ]


def load_documents():

    documents = {}

    paths = sorted(
        DOCUMENT_DIR.glob("*.json")
    )

    require(
        len(paths) == 100,
        f"Expected 100 documents, found {len(paths)}",
    )

    for path in paths:

        document = read_json(path)

        document_id = document["document_id"]

        require(
            document_id not in documents,
            f"Duplicate document: {document_id}",
        )

        content = document["text"]

        require(
            bool(content.strip()),
            f"Empty document: {document_id}",
        )

        require(
            len(content) == document["character_count"],
            f"Invalid character count: {document_id}",
        )

        documents[document_id] = document

    return documents


def load_ingestion_artifacts():

    documents = load_documents()

    vectors_path = EMBEDDING_DIR / "embeddings.npy"

    index_path = (
        EMBEDDING_DIR / "embedding_index.jsonl"
    )

    manifest_path = (
        EMBEDDING_DIR / "embedding_manifest.json"
    )

    manifest = read_json(manifest_path)

    # Verify artifact integrity.

    require(
        file_hash(CHUNKS_PATH)
        == manifest["source_chunks_sha256"],
        "Source chunk checksum mismatch.",
    )

    require(
        file_hash(vectors_path)
        == manifest["embeddings_sha256"],
        "Embedding checksum mismatch.",
    )

    require(
        file_hash(index_path)
        == manifest["index_sha256"],
        "Embedding index checksum mismatch.",
    )

    # Verify embedding configuration.

    require(
        manifest["embedding_model"] == EMBEDDING_MODEL,
        "Unexpected embedding model.",
    )

    require(
        manifest["embedding_version"] == EMBEDDING_VERSION,
        "Unexpected embedding version.",
    )

    require(
        manifest["dimensions"] == EMBEDDING_DIMENSIONS,
        "Unexpected embedding dimensions.",
    )

    require(
        manifest["normalized"] is True,
        "Embeddings must be normalized.",
    )

    # Load chunks, index and vectors.

    chunks = read_jsonl(CHUNKS_PATH)

    index = read_jsonl(index_path)

    vectors = np.load(
        vectors_path,
        allow_pickle=False,
    )

    total = len(chunks)

    require(
        total == 2640,
        f"Expected 2640 chunks, found {total}",
    )

    require(
        len(index) == total,
        "Embedding index count mismatch.",
    )

    require(
        manifest["vector_count"] == total,
        "Manifest vector count mismatch.",
    )

    require(
        vectors.shape
        == (total, EMBEDDING_DIMENSIONS),
        f"Unexpected vector shape: {vectors.shape}",
    )

    require(
        vectors.dtype == np.float32,
        "Expected float32 embeddings.",
    )

    require(
        np.isfinite(vectors).all(),
        "Non-finite embedding values detected.",
    )

    require(
        np.allclose(
            np.linalg.norm(vectors, axis=1),
            1.0,
            atol=1e-5,
            rtol=0,
        ),
        "Embedding normalization failed.",
    )

    # Validate row-level alignment.

    chunk_ids = set()

    covered_documents = set()

    metadata_fields = (
        "chunk_id",
        "document_id",
        "ticker",
        "fiscal_year",
        "section",
        "content_hash",
    )

    for row, (chunk, index_record) in enumerate(
        zip(chunks, index)
    ):

        chunk_id = chunk["chunk_id"]

        require(
            chunk_id not in chunk_ids,
            f"Duplicate chunk: {chunk_id}",
        )

        chunk_ids.add(chunk_id)

        require(
            index_record["vector_row"] == row,
            f"Incorrect vector row: {row}",
        )

        for field in metadata_fields:

            require(
                chunk[field] == index_record[field],
                f"Metadata mismatch: {row}, {field}",
            )

        document_id = chunk["document_id"]

        require(
            document_id in documents,
            f"Orphan chunk: {chunk_id}",
        )

        covered_documents.add(document_id)

        document = documents[document_id]

        for field in (
            "ticker",
            "fiscal_year",
            "section",
            "accession_number",
        ):

            require(
                chunk[field] == document[field],
                f"Document metadata mismatch: {chunk_id}",
            )

        require(
            1 <= chunk["token_count"] <= CHUNK_MAX_TOKENS,
            f"Invalid token count: {chunk_id}",
        )

        require(
            content_hash(chunk["text"])
            == chunk["content_hash"],
            f"Chunk content hash mismatch: {chunk_id}",
        )

        start = chunk["start_char"]
        end = chunk["end_char"]

        require(
            0 <= start < end <= len(document["text"]),
            f"Invalid source offsets: {chunk_id}",
        )

        require(
            document["text"][start:end] == chunk["text"],
            f"Source text mismatch: {chunk_id}",
        )

    require(
        covered_documents == set(documents),
        "Some documents have no chunks.",
    )

    return {
        "documents": documents,
        "chunks": chunks,
        "vectors": vectors,
        "manifest": manifest,
    }