import hashlib
import json

from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from rag.database import (
    get_writer_engine,
    get_reader_engine,
)

from rag.ingestion.reader import (
    load_ingestion_artifacts,
)

from rag.ingestion.prepare import (
    prepare_ingestion_records,
)

from rag.ingestion.loader import load_corpus


def database_snapshot(connection):

    digest = hashlib.sha256()

    documents = connection.execute(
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
            ORDER BY document_id
        """)
    ).all()

    chunks = connection.execute(
        text("""
            SELECT
                CAST(chunk_id AS TEXT),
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
                CAST(embedding AS TEXT),
                embedding_model,
                embedding_version,
                chunking_version
            FROM rag.chunks
            ORDER BY chunk_id
        """)
    ).all()

    for table, rows in (
        ("documents", documents),
        ("chunks", chunks),
    ):

        digest.update(table.encode("utf-8"))

        for row in rows:

            payload = json.dumps(
                list(row),
                ensure_ascii=False,
                separators=(",", ":"),
            )

            digest.update(payload.encode("utf-8"))
            digest.update(b"\n")

    return {
        "documents": len(documents),
        "chunks": len(chunks),
        "checksum": digest.hexdigest(),
    }


def test_idempotency(engine, artifacts):

    print("\nTEST 1: FULL CORPUS IDEMPOTENCY")

    with engine.connect() as connection:

        before = database_snapshot(connection)

    assert before["documents"] == 100
    assert before["chunks"] == 2640

    with engine.begin() as connection:

        documents, chunks = prepare_ingestion_records(
            connection,
            artifacts,
        )

        load_corpus(
            connection,
            documents,
            chunks,
        )

    with engine.connect() as connection:

        after = database_snapshot(connection)

    assert before == after, (
        "Corpus changed after repeat ingestion."
    )

    print("Document count unchanged: PASS")
    print("Chunk count unchanged: PASS")
    print("Content and vector checksum: PASS")
    print("IDEMPOTENCY TEST PASSED")


def test_failure_recovery(engine):

    print("\nTEST 2: TRANSACTION FAILURE RECOVERY")

    with engine.connect() as connection:

        before = database_snapshot(connection)

    try:

        with engine.begin() as connection:

            document_id = connection.execute(
                text("""
                    SELECT document_id
                    FROM rag.documents
                    ORDER BY document_id
                    LIMIT 1
                """)
            ).scalar_one()

            # Valid temporary change.

            connection.execute(
                text("""
                    UPDATE rag.documents
                    SET section_title = 'ROLLBACK_TEST'
                    WHERE document_id = :document_id
                """),
                {"document_id": document_id},
            )

            temporary_title = connection.execute(
                text("""
                    SELECT section_title
                    FROM rag.documents
                    WHERE document_id = :document_id
                """),
                {"document_id": document_id},
            ).scalar_one()

            assert temporary_title == "ROLLBACK_TEST"

            print("Temporary modification: PASS")

            # Invalid change: violates token-count constraint.

            connection.execute(
                text("""
                    UPDATE rag.chunks
                    SET token_count = -1
                    WHERE chunk_id = (
                        SELECT chunk_id
                        FROM rag.chunks
                        ORDER BY chunk_id
                        LIMIT 1
                    )
                """)
            )

    except DBAPIError as error:

        sqlstate = getattr(
            error.orig,
            "sqlstate",
            None,
        )

        assert sqlstate == "23514", (
            f"Unexpected database error: {sqlstate}"
        )

        print("Constraint violation detected: PASS")
        print("SQLSTATE: 23514")

    else:

        raise AssertionError(
            "Invalid database write was accepted."
        )

    with engine.connect() as connection:

        after = database_snapshot(connection)

    assert before == after, (
        "Database changed after failed transaction."
    )

    print("Original database state restored: PASS")
    print("FAILURE RECOVERY TEST PASSED")


def test_reader_restriction(engine):

    print("\nTEST 3: READER WRITE RESTRICTION")

    try:

        with engine.begin() as connection:

            connection.execute(
                text("""
                    UPDATE rag.documents
                    SET section_title = section_title
                    WHERE FALSE
                """)
            )

    except DBAPIError as error:

        sqlstate = getattr(
            error.orig,
            "sqlstate",
            None,
        )

        assert sqlstate in ("25006", "42501")

        print(f"SQLSTATE: {sqlstate}")
        print("Reader write attempt denied: PASS")

    else:

        raise AssertionError(
            "Reader unexpectedly has write access."
        )

    print("READER RESTRICTION TEST PASSED")


def main():

    artifacts = load_ingestion_artifacts()

    writer = get_writer_engine()
    reader = get_reader_engine()

    try:

        test_idempotency(writer, artifacts)

        test_failure_recovery(writer)

        test_reader_restriction(reader)

        with reader.connect() as connection:

            final = database_snapshot(connection)

        assert final["documents"] == 100
        assert final["chunks"] == 2640

        print("\n" + "=" * 60)
        print("FINAL DATABASE STATE")
        print("=" * 60)

        print(f"Documents: {final['documents']}")
        print(f"Chunks: {final['chunks']}")
        print(f"Corpus checksum: {final['checksum']}")

        print(
            "\nALL INGESTION RELIABILITY TESTS PASSED"
        )

    finally:

        writer.dispose()
        reader.dispose()


if __name__ == "__main__":
    main()