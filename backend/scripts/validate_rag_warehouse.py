import json
from collections import Counter

import numpy as np
from sqlalchemy import text

from rag.database import get_reader_engine

from rag.ingestion.reader import (
    load_ingestion_artifacts,
    content_hash,
    require,
)

from rag.ingestion.prepare import (
    prepare_ingestion_records,
)


def validate_documents(connection, expected):

    rows = connection.execute(
        text("""
            SELECT
                document_id,
                filing_id,
                section,
                section_name,
                section_title,
                content,
                paragraph_count,
                word_count,
                character_count,
                content_hash
            FROM rag.documents
        """)
    ).mappings().all()

    actual = {
        row["document_id"]: dict(row)
        for row in rows
    }

    require(
        set(actual) == {
            row["document_id"] for row in expected
        },
        "Document ID coverage mismatch.",
    )

    checks = 0

    for record in expected:

        document_id = record["document_id"]
        stored = actual[document_id]

        for field, value in record.items():

            require(
                stored[field] == value,
                f"Document mismatch: {document_id}, {field}",
            )

            checks += 1

        require(
            content_hash(stored["content"])
            == stored["content_hash"],
            f"Document hash mismatch: {document_id}",
        )

        checks += 1

    print(f"Documents reconciled: {len(actual)}")
    print(f"Document integrity checks: {checks}")

    return actual, checks


def validate_chunks(connection, expected, documents):

    rows = connection.execute(
        text("""
            SELECT
                CAST(chunk_id AS TEXT) AS chunk_id,
                document_id,
                chunk_index,
                content,
                token_count,
                character_count,
                start_char,
                end_char,
                start_token,
                end_token,
                content_hash,
                CAST(embedding AS TEXT) AS embedding,
                embedding_model,
                embedding_version,
                chunking_version,
                search_vector <> ''::tsvector
                    AS searchable
            FROM rag.chunks
        """)
    ).mappings().all()

    actual = {
        row["chunk_id"]: dict(row)
        for row in rows
    }

    require(
        set(actual) == {
            row["chunk_id"] for row in expected
        },
        "Chunk ID coverage mismatch.",
    )

    checks = 0
    max_vector_error = 0.0

    for record in expected:

        chunk_id = record["chunk_id"]
        stored = actual[chunk_id]

        # Reconcile all non-vector fields.

        for field, value in record.items():

            if field == "embedding":
                continue

            require(
                stored[field] == value,
                f"Chunk mismatch: {chunk_id}, {field}",
            )

            checks += 1

        # Verify the stored content hash.

        require(
            content_hash(stored["content"])
            == stored["content_hash"],
            f"Chunk hash mismatch: {chunk_id}",
        )

        checks += 1

        # Verify exact source document lineage.

        parent = documents[stored["document_id"]]

        source_text = parent["content"][
            stored["start_char"]:stored["end_char"]
        ]

        require(
            source_text == stored["content"],
            f"Source lineage mismatch: {chunk_id}",
        )

        checks += 1

        # Reconcile every stored embedding.

        stored_vector = np.asarray(
            json.loads(stored["embedding"]),
            dtype=np.float32,
        )

        expected_vector = np.asarray(
            record["embedding"],
            dtype=np.float32,
        )

        require(
            stored_vector.shape == (384,),
            f"Invalid dimensions: {chunk_id}",
        )

        checks += 1

        require(
            np.isfinite(stored_vector).all(),
            f"Invalid vector values: {chunk_id}",
        )

        checks += 1

        error = float(
            np.max(
                np.abs(stored_vector - expected_vector)
            )
        )

        max_vector_error = max(
            max_vector_error,
            error,
        )

        require(
            np.array_equal(
                stored_vector,
                expected_vector,
            ),
            f"Vector mismatch: {chunk_id}",
        )

        checks += 1

        require(
            abs(
                np.linalg.norm(stored_vector) - 1.0
            ) <= 1e-5,
            f"Vector normalization mismatch: {chunk_id}",
        )

        checks += 1

        require(
            stored["searchable"],
            f"Empty search vector: {chunk_id}",
        )

        checks += 1

    print(f"Chunks reconciled: {len(actual)}")
    print(f"Vectors reconciled: {len(actual)}")
    print(f"Chunk integrity checks: {checks}")
    print(f"Maximum vector error: {max_vector_error}")

    return actual, checks


def validate_coverage(documents, chunks):

    filing_counts = Counter(
        document["filing_id"]
        for document in documents.values()
    )

    section_counts = Counter(
        document["section"]
        for document in documents.values()
    )

    chunk_counts = Counter(
        chunk["document_id"]
        for chunk in chunks.values()
    )

    require(
        len(filing_counts) == 25,
        "Filing coverage mismatch.",
    )

    require(
        all(
            count == 4
            for count in filing_counts.values()
        ),
        "Incomplete filing section coverage.",
    )

    require(
        section_counts == {
            "1": 25,
            "1A": 25,
            "7": 25,
            "7A": 25,
        },
        "Section coverage mismatch.",
    )

    require(
        set(chunk_counts) == set(documents),
        "Document-to-chunk coverage mismatch.",
    )

    print("Filing coverage: PASS")
    print("Section coverage: PASS")
    print("Document-to-chunk coverage: PASS")


def main():

    print("=" * 65)
    print("RAG WAREHOUSE RECONCILIATION")
    print("=" * 65)

    artifacts = load_ingestion_artifacts()

    engine = get_reader_engine()

    try:

        with engine.connect() as connection:

            connection.execute(
                text(
                    "SET TRANSACTION ISOLATION LEVEL "
                    "REPEATABLE READ, READ ONLY"
                )
            )

            expected_documents, expected_chunks = (
                prepare_ingestion_records(
                    connection,
                    artifacts,
                )
            )

            documents, document_checks = (
                validate_documents(
                    connection,
                    expected_documents,
                )
            )

            chunks, chunk_checks = validate_chunks(
                connection,
                expected_chunks,
                documents,
            )

            validate_coverage(documents, chunks)

        print("\n" + "=" * 65)
        print("RECONCILIATION SUMMARY")
        print("=" * 65)

        print(f"Documents: {len(documents)}")
        print(f"Chunks: {len(chunks)}")
        print(f"Vectors: {len(chunks)}")

        print(
            "Total row-level checks:",
            document_checks + chunk_checks,
        )

        print("Failed checks: 0")

        print(
            "\nALL RAG WAREHOUSE "
            "RECONCILIATION CHECKS PASSED"
        )

    finally:

        engine.dispose()


if __name__ == "__main__":
    main()