
import json

from pathlib import Path
from statistics import mean

from rag.chunking.chunker import chunk_document

from rag.config import CHUNK_MAX_TOKENS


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

print("=" * 65)
print("FINANCIAL DOCUMENT CHUNKING TEST")
print("=" * 65)

print("Company:", document["ticker"])
print("Fiscal year:", document["fiscal_year"])
print("Section:", document["section_name"])
print("Original words:", document["word_count"])
print("Generated chunks:", len(chunks))


token_counts = [
    chunk["token_count"]
    for chunk in chunks
]

assert chunks, "No chunks generated"

assert all(
    0 < count <= CHUNK_MAX_TOKENS
    for count in token_counts
), "Invalid token count"


for index, chunk in enumerate(chunks):

    assert chunk["chunk_index"] == index

    assert chunk["text"] == document["text"][
        chunk["start_char"]:chunk["end_char"]
    ], "Source text mismatch"

    assert chunk["text"].strip()

    if index > 0:

        previous = chunks[index - 1]

        assert (
            chunk["start_token"]
            > previous["start_token"]
        ), "No forward progress"

        assert (
            chunk["start_token"]
            <= previous["end_token"]
        ), "Token coverage gap"


assert chunks[0]["start_char"] == 0

assert (
    chunks[-1]["end_char"]
    == len(document["text"])
)

print("\nCHUNK STATISTICS")

print("Minimum tokens:", min(token_counts))
print("Maximum tokens:", max(token_counts))
print("Average tokens:", round(mean(token_counts), 2))
print("Total chunk tokens:", sum(token_counts))

print("\nFIRST THREE CHUNKS")

for chunk in chunks[:3]:

    print("\n" + "-" * 65)

    print("Chunk:", chunk["chunk_index"])
    print("Tokens:", chunk["token_count"])

    print(
        "Character range:",
        chunk["start_char"],
        "-",
        chunk["end_char"],
    )

    print("\nPreview:")
    print(chunk["text"][:500])


print("\nALL CHUNKING CHECKS PASSED")
