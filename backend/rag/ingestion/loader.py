import json

from sqlalchemy import text

from rag.ingestion.reader import require


DOCUMENT_BATCH_SIZE = 25
CHUNK_BATCH_SIZE = 100


DOCUMENT_UPSERT = text("""
    INSERT INTO rag.documents (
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
    )
    VALUES (
        :document_id,
        :filing_id,
        :section,
        :section_name,
        :section_title,
        :content,
        :paragraph_count,
        :word_count,
        :character_count,
        :content_hash
    )
    ON CONFLICT (document_id)
    DO UPDATE SET
        filing_id = EXCLUDED.filing_id,
        section = EXCLUDED.section,
        section_name = EXCLUDED.section_name,
        section_title = EXCLUDED.section_title,
        content = EXCLUDED.content,
        paragraph_count = EXCLUDED.paragraph_count,
        word_count = EXCLUDED.word_count,
        character_count = EXCLUDED.character_count,
        content_hash = EXCLUDED.content_hash,
        updated_at = NOW()
""")


CHUNK_UPSERT = text("""
    INSERT INTO rag.chunks (
        chunk_id,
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
        embedding,
        embedding_model,
        embedding_version,
        chunking_version
    )
    VALUES (
        CAST(:chunk_id AS UUID),
        :document_id,
        :chunk_index,
        :content,
        :token_count,
        :character_count,
        :start_char,
        :end_char,
        :start_token,
        :end_token,
        :content_hash,
        CAST(:embedding AS extensions.vector(384)),
        :embedding_model,
        :embedding_version,
        :chunking_version
    )
    ON CONFLICT (chunk_id)
    DO UPDATE SET
        document_id = EXCLUDED.document_id,
        chunk_index = EXCLUDED.chunk_index,
        content = EXCLUDED.content,
        token_count = EXCLUDED.token_count,
        character_count = EXCLUDED.character_count,
        start_char = EXCLUDED.start_char,
        end_char = EXCLUDED.end_char,
        start_token = EXCLUDED.start_token,
        end_token = EXCLUDED.end_token,
        content_hash = EXCLUDED.content_hash,
        embedding = EXCLUDED.embedding,
        embedding_model = EXCLUDED.embedding_model,
        embedding_version = EXCLUDED.embedding_version,
        chunking_version = EXCLUDED.chunking_version,
        updated_at = NOW()
""")


def generate_batches(records, batch_size):

    require(
        batch_size > 0,
        "Batch size must be positive.",
    )

    for start in range(0, len(records), batch_size):

        yield records[start:start + batch_size]


def upsert_documents(connection, documents):

    processed = 0

    for batch in generate_batches(
        documents,
        DOCUMENT_BATCH_SIZE,
    ):

        connection.execute(
            DOCUMENT_UPSERT,
            batch,
        )

        processed += len(batch)

        print(
            f"Documents processed: "
            f"{processed}/{len(documents)}"
        )

    return processed


def upsert_chunks(connection, chunks):

    processed = 0

    for batch in generate_batches(
        chunks,
        CHUNK_BATCH_SIZE,
    ):

        parameters = []

        for record in batch:

            prepared = dict(record)

            prepared["embedding"] = json.dumps(
                record["embedding"],
                separators=(",", ":"),
                allow_nan=False,
            )

            parameters.append(prepared)

        connection.execute(
            CHUNK_UPSERT,
            parameters,
        )

        processed += len(batch)

        print(
            f"Chunks processed: "
            f"{processed}/{len(chunks)}"
        )

    return processed


def validate_database_counts(
    connection,
    expected_documents,
    expected_chunks,
):

    document_count = connection.execute(
        text("SELECT COUNT(*) FROM rag.documents")
    ).scalar_one()

    chunk_count = connection.execute(
        text("SELECT COUNT(*) FROM rag.chunks")
    ).scalar_one()

    require(
        document_count == expected_documents,
        f"Document count mismatch: {document_count}",
    )

    require(
        chunk_count == expected_chunks,
        f"Chunk count mismatch: {chunk_count}",
    )

    orphan_count = connection.execute(
        text("""
            SELECT COUNT(*)
            FROM rag.chunks AS c
            LEFT JOIN rag.documents AS d
                ON c.document_id = d.document_id
            WHERE d.document_id IS NULL
        """)
    ).scalar_one()

    require(
        orphan_count == 0,
        f"Orphan chunks detected: {orphan_count}",
    )

    return {
        "documents": document_count,
        "chunks": chunk_count,
        "orphans": orphan_count,
    }


def load_corpus(connection, documents, chunks):

    upsert_documents(connection, documents)

    upsert_chunks(connection, chunks)

    return validate_database_counts(
        connection,
        expected_documents=len(documents),
        expected_chunks=len(chunks),
    )