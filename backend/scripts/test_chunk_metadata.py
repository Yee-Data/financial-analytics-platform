
import json
import uuid

from pathlib import Path

from rag.chunking.chunker import chunk_document

from rag.chunking.metadata import (
    enrich_document_chunks,
    generate_content_hash,
)


PROJECT_ROOT = Path(__file__).resolve().parents[2]

DOCUMENT_PATH = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "documents"
    / "MSFT_2025_item_1A.json"
)


document = json.loads(
    DOCUMENT_PATH.read_text(encoding="utf-8")
)

chunks = chunk_document(document)

enriched = enrich_document_chunks(
    document,
    chunks,
)

repeated = enrich_document_chunks(
    document,
    chunk_document(document),
)

assert enriched

assert len(enriched) == len(chunks)

assert enriched == repeated, (
    "Chunk generation is not deterministic"
)

chunk_ids = [
    chunk["chunk_id"]
    for chunk in enriched
]

assert len(chunk_ids) == len(set(chunk_ids)), (
    "Duplicate chunk identifiers"
)


for chunk in enriched:

    assert uuid.UUID(chunk["chunk_id"]).version == 5

    assert chunk["document_id"] == document[
        "document_id"
    ]

    assert chunk["ticker"] == document["ticker"]

    assert chunk["fiscal_year"] == document[
        "fiscal_year"
    ]

    assert chunk["section"] == document["section"]

    assert chunk["source_url"] == document[
        "source_url"
    ]

    assert chunk["content_hash"] == (
        generate_content_hash(chunk["text"])
    )

    assert chunk["text"] == document["text"][
        chunk["start_char"]:chunk["end_char"]
    ]

    assert chunk["character_count"] == len(
        chunk["text"]
    )


print("=" * 65)
print("CHUNK METADATA VALIDATION")
print("=" * 65)

print("Document:", document["document_id"])
print("Total chunks:", len(enriched))
print("Unique chunk IDs:", len(set(chunk_ids)))

print("\nDeterministic IDs: PASSED")
print("Content integrity: PASSED")
print("Metadata consistency: PASSED")
print("Source lineage: PASSED")

print("\nSAMPLE ENRICHED CHUNK")

sample = enriched[0].copy()
sample["text"] = sample["text"][:300] + "..."

print(
    json.dumps(
        sample,
        indent=2,
        ensure_ascii=False,
    )
)

print("\nALL METADATA CHECKS PASSED")
