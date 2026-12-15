from sqlalchemy import text

from rag.database import get_writer_engine

from rag.ingestion.reader import (
    load_ingestion_artifacts,
)

from rag.ingestion.prepare import (
    prepare_ingestion_records,
)

from rag.ingestion.loader import (
    upsert_documents,
    upsert_chunks,
)


def get_counts(connection):

    documents = connection.execute(
        text("SELECT COUNT(*) FROM rag.documents")
    ).scalar_one()

    chunks = connection.execute(
        text("SELECT COUNT(*) FROM rag.chunks")
    ).scalar_one()

    return documents, chunks


def main():

    artifacts = load_ingestion_artifacts()

    engine = get_writer_engine()

    try:

        with engine.connect() as connection:

            documents, chunks = prepare_ingestion_records(
                connection,
                artifacts,
            )

            initial_counts = get_counts(connection)

        sample_document = documents[0]

        sample_chunk = next(
            chunk for chunk in chunks
            if chunk["document_id"]
            == sample_document["document_id"]
        )

        assert initial_counts == (0, 0), (
            "Smoke test expects an empty RAG database."
        )

        print("Initial database counts:", initial_counts)

        with engine.connect() as connection:

            transaction = connection.begin()

            try:

                upsert_documents(
                    connection,
                    [sample_document],
                )

                upsert_chunks(
                    connection,
                    [sample_chunk],
                )

                inserted_counts = get_counts(connection)

                assert inserted_counts == (1, 1)

                print("Temporary insertion: PASS")

                dimensions = connection.execute(
                    text("""
                        SELECT extensions.vector_dims(
                            embedding
                        )
                        FROM rag.chunks
                        WHERE chunk_id = CAST(:id AS UUID)
                    """),
                    {"id": sample_chunk["chunk_id"]},
                ).scalar_one()

                assert dimensions == 384

                print("Stored vector dimensions:", dimensions)

                # Repeat the same upserts.

                upsert_documents(
                    connection,
                    [sample_document],
                )

                upsert_chunks(
                    connection,
                    [sample_chunk],
                )

                assert get_counts(connection) == (1, 1)

                print("Duplicate prevention: PASS")

            finally:

                transaction.rollback()

                print("Transaction rolled back.")

        with engine.connect() as connection:

            final_counts = get_counts(connection)

        assert final_counts == initial_counts

        print("Final database counts:", final_counts)

        print("Rollback integrity: PASS")

        print("\nALL RAG LOADER SMOKE TESTS PASSED")

    finally:

        engine.dispose()


if __name__ == "__main__":
    main()