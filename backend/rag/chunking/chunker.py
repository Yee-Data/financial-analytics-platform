
from bisect import bisect_right

from rag.config import (
    CHUNK_MAX_TOKENS,
    CHUNK_OVERLAP_TOKENS,
)

from rag.chunking.tokenizer import (
    get_tokenizer,
    count_tokens,
)


def chunk_document(
    document,
    max_tokens=CHUNK_MAX_TOKENS,
    overlap_tokens=CHUNK_OVERLAP_TOKENS,
):

    if not 0 <= overlap_tokens < max_tokens:
        raise ValueError(
            "Overlap must be smaller than chunk size"
        )

    text = document["text"]
    paragraphs = document["paragraphs"]

    if not text.strip():
        return []

    if text != "\n\n".join(paragraphs):
        raise ValueError(
            "Document text and paragraphs are inconsistent"
        )

    tokenizer = get_tokenizer()

    if not tokenizer.is_fast:
        raise ValueError(
            "A fast tokenizer is required for offsets"
        )

    encoded = tokenizer(
        text,
        add_special_tokens=False,
        return_offsets_mapping=True,
        truncation=False,
        verbose=False,
    )

    offsets = encoded["offset_mapping"]

    if not offsets:
        return []

    total_tokens = len(offsets)

    token_end_offsets = [
        end for _, end in offsets
    ]

    # Identify paragraph boundaries.
    paragraph_boundaries = []

    cursor = 0

    for paragraph in paragraphs:

        cursor += len(paragraph)

        boundary = bisect_right(
            token_end_offsets,
            cursor,
        )

        if boundary > 0:
            paragraph_boundaries.append(boundary)

        cursor += 2

    paragraph_boundaries = sorted(
        set(paragraph_boundaries)
    )

    chunks = []

    start = 0

    while start < total_tokens:

        hard_end = min(
            start + max_tokens,
            total_tokens,
        )

        end = hard_end

        # Prefer paragraph boundaries without
        # creating unnecessarily small chunks.
        minimum_end = start + max(
            max_tokens // 2,
            overlap_tokens + 1,
        )

        if hard_end < total_tokens:

            boundary_index = bisect_right(
                paragraph_boundaries,
                hard_end,
            ) - 1

            if boundary_index >= 0:

                candidate = paragraph_boundaries[
                    boundary_index
                ]

                if candidate >= minimum_end:
                    end = candidate

        # Extract original text using offsets.
        while end > start:

            char_start = (
                0 if start == 0
                else offsets[start][0]
            )

            char_end = (
                len(text) if end == total_tokens
                else offsets[end - 1][1]
            )

            chunk_text = text[
                char_start:char_end
            ]

            actual_tokens = count_tokens(
                chunk_text
            )

            if actual_tokens <= max_tokens:
                break

            end -= 1

        if end <= start:
            raise RuntimeError(
                "Unable to generate a valid chunk"
            )

        if not chunk_text.strip():
            raise RuntimeError(
                "Empty chunk generated"
            )

        chunks.append({
            "chunk_index": len(chunks),
            "text": chunk_text,
            "token_count": actual_tokens,
            "character_count": len(chunk_text),
            "start_token": start,
            "end_token": end,
            "start_char": char_start,
            "end_char": char_end,
        })

        if end == total_tokens:
            break

        # Ensure forward progress.
        start = max(
            start + 1,
            end - overlap_tokens,
        )

    return chunks
