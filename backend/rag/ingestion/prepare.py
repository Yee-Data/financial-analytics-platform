from sqlalchemy import text

from rag.ingestion.reader import (
    require,
    content_hash,
)


def load_filing_lookup(connection):

    rows = connection.execute(
        text("""
            SELECT
                filing_id,
                accession_number,
                fiscal_year,
                report_date,
                filing_date,
                source_url
            FROM analytics.dim_filing
        """)
    ).mappings().all()

    lookup = {
        row["accession_number"]: dict(row)
        for row in rows
    }

    require(
        len(lookup) == 25,
        "Expected 25 unique warehouse filings.",
    )

    return lookup


def prepare_document_records(documents, filing_lookup):

    records = []

    for document_id, document in documents.items():

        accession = document["accession_number"]

        require(
            accession in filing_lookup,
            f"Unknown filing: {accession}",
        )

        filing = filing_lookup[accession]

        require(
            filing["fiscal_year"] == document["fiscal_year"],
            f"Fiscal year mismatch: {document_id}",
        )

        require(
            str(filing["report_date"])
            == document["report_date"],
            f"Report date mismatch: {document_id}",
        )

        require(
            str(filing["filing_date"])
            == document["filing_date"],
            f"Filing date mismatch: {document_id}",
        )

        require(
            filing["source_url"] == document["source_url"],
            f"Source URL mismatch: {document_id}",
        )

        records.append({
            "document_id": document_id,
            "filing_id": filing["filing_id"],
            "section": document["section"],
            "section_name": document["section_name"],
            "section_title": document["section_title"],
            "content": document["text"],
            "paragraph_count": document["paragraph_count"],
            "word_count": document["word_count"],
            "character_count": document["character_count"],
            "content_hash": content_hash(document["text"]),
        })

    return records


def prepare_chunk_records(chunks, vectors, manifest):

    records = []

    require(
        len(chunks) == len(vectors),
        "Chunk and vector counts do not match.",
    )

    for chunk, vector in zip(chunks, vectors):

        records.append({
            "chunk_id": chunk["chunk_id"],
            "document_id": chunk["document_id"],
            "chunk_index": chunk["chunk_index"],
            "content": chunk["text"],
            "token_count": chunk["token_count"],
            "character_count": chunk["character_count"],
            "start_char": chunk["start_char"],
            "end_char": chunk["end_char"],
            "start_token": chunk["start_token"],
            "end_token": chunk["end_token"],
            "content_hash": chunk["content_hash"],
            "embedding": vector.tolist(),
            "embedding_model": manifest["embedding_model"],
            "embedding_version": manifest["embedding_version"],
            "chunking_version": chunk["chunking_version"],
        })

    return records


def prepare_ingestion_records(connection, artifacts):

    filing_lookup = load_filing_lookup(connection)

    documents = prepare_document_records(
        artifacts["documents"],
        filing_lookup,
    )

    chunks = prepare_chunk_records(
        artifacts["chunks"],
        artifacts["vectors"],
        artifacts["manifest"],
    )

    document_ids = {
        record["document_id"]
        for record in documents
    }

    require(
        len(document_ids) == len(documents),
        "Duplicate prepared document IDs.",
    )

    filing_sections = {
        (record["filing_id"], record["section"])
        for record in documents
    }

    require(
        len(filing_sections) == len(documents),
        "Duplicate filing-section combinations.",
    )

    chunk_positions = {
        (record["document_id"], record["chunk_index"])
        for record in chunks
    }

    require(
        len(chunk_positions) == len(chunks),
        "Duplicate chunk positions.",
    )

    require(
        all(
            record["document_id"] in document_ids
            for record in chunks
        ),
        "Orphan chunks detected.",
    )

    return documents, chunks