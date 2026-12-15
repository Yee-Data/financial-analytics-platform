from time import perf_counter

from rag.database import get_writer_engine

from rag.ingestion.reader import (
    load_ingestion_artifacts,
)

from rag.ingestion.prepare import (
    prepare_ingestion_records,
)

from rag.ingestion.loader import (
    load_corpus,
)


def main():

    started_at = perf_counter()

    print("=" * 65)
    print("FINANCIAL RAG CORPUS INGESTION")
    print("=" * 65)

    print("\n[1/4] Validating local artifacts...")

    artifacts = load_ingestion_artifacts()

    print("Artifact validation: PASS")

    engine = get_writer_engine()

    try:

        # Automatically commits on success.
        # Automatically rolls back on exception.

        with engine.begin() as connection:

            print("\n[2/4] Preparing database records...")

            documents, chunks = prepare_ingestion_records(
                connection,
                artifacts,
            )

            print(f"Documents prepared: {len(documents)}")
            print(f"Chunks prepared: {len(chunks)}")

            print("\n[3/4] Loading financial corpus...")

            results = load_corpus(
                connection,
                documents,
                chunks,
            )

            print("\n[4/4] Database validation: PASS")

        # Transaction has committed at this point.

        elapsed = perf_counter() - started_at

        print("\n" + "=" * 65)
        print("INGESTION SUMMARY")
        print("=" * 65)

        print(f"Documents: {results['documents']}")
        print(f"Chunks: {results['chunks']}")
        print(f"Orphan chunks: {results['orphans']}")
        print(f"Elapsed time: {elapsed:.2f} seconds")

        print("Transaction: COMMITTED")

        print("\nRAG CORPUS INGESTION SUCCESSFUL")

    finally:

        engine.dispose()


if __name__ == "__main__":
    main()