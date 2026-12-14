
import hashlib
import uuid


CHUNKING_VERSION = "1.0.0"


def generate_content_hash(text):

    return hashlib.sha256(
        text.encode("utf-8")
    ).hexdigest()


def generate_chunk_id(document_id, chunk):

    content_hash = generate_content_hash(
        chunk["text"]
    )

    identity = (
        f"{document_id}:"
        f"{CHUNKING_VERSION}:"
        f"{chunk['start_char']}:"
        f"{chunk['end_char']}:"
        f"{content_hash}"
    )

    return str(
        uuid.uuid5(
            uuid.NAMESPACE_URL,
            identity,
        )
    )


def enrich_chunk(document, chunk):

    original_text = document["text"][
        chunk["start_char"]:chunk["end_char"]
    ]

    if original_text != chunk["text"]:
        raise ValueError(
            "Chunk source text mismatch"
        )

    return {
        "chunk_id": generate_chunk_id(
            document["document_id"],
            chunk,
        ),

        "document_id": document["document_id"],

        "chunk_index": chunk["chunk_index"],

        "ticker": document["ticker"],
        "cik": document["cik"],
        "fiscal_year": document["fiscal_year"],
        "form": document["form"],

        "section": document["section"],
        "section_name": document["section_name"],
        "section_title": document["section_title"],

        "accession_number": document[
            "accession_number"
        ],

        "filing_date": document["filing_date"],
        "report_date": document["report_date"],

        "source_url": document["source_url"],
        "local_path": document["local_path"],

        "text": chunk["text"],
        "token_count": chunk["token_count"],

        "character_count": chunk[
            "character_count"
        ],

        "start_char": chunk["start_char"],
        "end_char": chunk["end_char"],

        "start_token": chunk["start_token"],
        "end_token": chunk["end_token"],

        "content_hash": generate_content_hash(
            chunk["text"]
        ),

        "chunking_version": CHUNKING_VERSION,
    }


def enrich_document_chunks(document, chunks):

    return [
        enrich_chunk(document, chunk)
        for chunk in chunks
    ]

