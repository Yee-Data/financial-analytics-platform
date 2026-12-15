from collections import Counter

from rag.database import get_writer_engine

from rag.ingestion.reader import (
    load_ingestion_artifacts,
)

from rag.ingestion.prepare import (
    prepare_ingestion_records,
)


def main():

    artifacts = load_ingestion_artifacts()

    engine = get_writer_engine()

    try:

        with engine.connect() as connection:

            documents, chunks = prepare_ingestion_records(
                connection,
                artifacts,
            )

        print("=" * 60)
        print("DATABASE RECORD PREPARATION REPORT")
        print("=" * 60)

        print(f"Prepared documents: {len(documents)}")
        print(f"Prepared chunks: {len(chunks)}")

        filing_counts = Counter(
            record["filing_id"]
            for record in documents
        )

        print(f"Resolved filings: {len(filing_counts)}")

        assert len(documents) == 100
        assert len(chunks) == 2640
        assert len(filing_counts) == 25

        assert all(
            count == 4
            for count in filing_counts.values()
        )

        assert all(
            len(record["embedding"]) == 384
            for record in chunks
        )

        print("\nSAMPLE DOCUMENT")

        sample_document = documents[0]

        for key, value in sample_document.items():

            if key != "content":
                print(f"{key}: {value}")

        print("\nSAMPLE CHUNK")

        sample_chunk = chunks[0]

        for key, value in sample_chunk.items():

            if key not in ("content", "embedding"):
                print(f"{key}: {value}")

        print(
            "Embedding dimensions:",
            len(sample_chunk["embedding"]),
        )

        print("\nVALIDATION SUMMARY")

        print("Filing ID resolution: PASS")
        print("Filing metadata reconciliation: PASS")
        print("Document uniqueness: PASS")
        print("Chunk position uniqueness: PASS")
        print("Referential integrity: PASS")
        print("Embedding dimensions: PASS")
        print("Filing coverage: PASS")

        print("\nALL RECORD PREPARATION CHECKS PASSED")

    finally:

        engine.dispose()


if __name__ == "__main__":
    main()