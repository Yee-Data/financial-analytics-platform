
import json
import time
import hashlib

from pathlib import Path
from datetime import datetime, timezone

import numpy as np

from rag.embeddings.encoder import (
    get_embedding_model,
    encode_passages,
    validate_vectors,
)

from rag.config import (
    EMBEDDING_MODEL,
    EMBEDDING_DIMENSIONS,
    EMBEDDING_BATCH_SIZE,
    EMBEDDING_DEVICE,
    EMBEDDING_VERSION,
    EMBEDDING_NORMALIZE,
)


PROJECT_ROOT = Path(__file__).resolve().parents[2]

PROCESSED_DIR = (
    PROJECT_ROOT / "data" / "processed"
)

CHUNKS_PATH = (
    PROCESSED_DIR
    / "chunks"
    / "financial_chunks.jsonl"
)

OUTPUT_DIR = PROCESSED_DIR / "embeddings"

OUTPUT_DIR.mkdir(
    parents=True,
    exist_ok=True,
)

VECTOR_PATH = OUTPUT_DIR / "embeddings.npy"

INDEX_PATH = OUTPUT_DIR / "embedding_index.jsonl"

MANIFEST_PATH = OUTPUT_DIR / "embedding_manifest.json"


def file_hash(path):

    digest = hashlib.sha256()

    with path.open("rb") as file:

        for block in iter(
            lambda: file.read(1024 * 1024),
            b"",
        ):
            digest.update(block)

    return digest.hexdigest()


def main():

    with CHUNKS_PATH.open(
        encoding="utf-8"
    ) as file:

        chunks = [
            json.loads(line)
            for line in file
            if line.strip()
        ]

    if not chunks:
        raise ValueError("No chunks available")

    ids = [
        chunk["chunk_id"]
        for chunk in chunks
    ]

    if len(ids) != len(set(ids)):
        raise ValueError("Duplicate chunk IDs")

    source_hash = file_hash(CHUNKS_PATH)

    total = len(chunks)

    vectors = np.empty(
        (total, EMBEDDING_DIMENSIONS),
        dtype=np.float32,
    )

    print("=" * 70)
    print("FULL CORPUS EMBEDDING GENERATION")
    print("=" * 70)

    print("Model:", EMBEDDING_MODEL)
    print("Device:", EMBEDDING_DEVICE)
    print("Batch size:", EMBEDDING_BATCH_SIZE)
    print("Total chunks:", total)
    print("Dimensions:", EMBEDDING_DIMENSIONS)

    get_embedding_model()

    start = time.perf_counter()

    # Process larger groups while the encoder
    # uses the configured internal batch size.
    group_size = 128

    for offset in range(0, total, group_size):

        end = min(
            offset + group_size,
            total,
        )

        passages = [
            chunk["text"]
            for chunk in chunks[offset:end]
        ]

        batch_vectors = encode_passages(
            passages,
            batch_size=EMBEDDING_BATCH_SIZE,
        )

        vectors[offset:end] = batch_vectors

        elapsed = time.perf_counter() - start

        throughput = end / elapsed

        remaining = (
            (total - end) / throughput
        )

        print(
            f"[{end:5}/{total}] "
            f"{end / total:6.2%} | "
            f"{throughput:.2f} chunks/sec | "
            f"ETA: {remaining:.1f}s",
            flush=True,
        )

    elapsed = time.perf_counter() - start

    validate_vectors(
        vectors,
        expected_count=total,
    )

    if file_hash(CHUNKS_PATH) != source_hash:
        raise RuntimeError(
            "Source chunks changed during processing"
        )

    temp_vectors = OUTPUT_DIR / "embeddings.tmp.npy"

    temp_index = OUTPUT_DIR / "embedding_index.tmp"

    temp_manifest = OUTPUT_DIR / "embedding_manifest.tmp"

    np.save(
        temp_vectors,
        vectors,
        allow_pickle=False,
    )

    with temp_index.open(
        "w", encoding="utf-8"
    ) as file:

        for row, chunk in enumerate(chunks):

            record = {
                "vector_row": row,
                "chunk_id": chunk["chunk_id"],
                "document_id": chunk["document_id"],
                "ticker": chunk["ticker"],
                "fiscal_year": chunk["fiscal_year"],
                "section": chunk["section"],
                "content_hash": chunk["content_hash"],
            }

            file.write(
                json.dumps(record) + "\n"
            )

    manifest = {
        "embedding_model": EMBEDDING_MODEL,
        "embedding_version": EMBEDDING_VERSION,
        "dimensions": EMBEDDING_DIMENSIONS,
        "dtype": "float32",
        "normalized": EMBEDDING_NORMALIZE,
        "device": EMBEDDING_DEVICE,
        "batch_size": EMBEDDING_BATCH_SIZE,
        "vector_count": total,
        "source_chunks_sha256": source_hash,
        "embeddings_sha256": file_hash(temp_vectors),
        "index_sha256": file_hash(temp_index),
        "encoding_seconds": round(elapsed, 2),
        "chunks_per_second": round(total / elapsed, 2),
        "generated_at": datetime.now(
            timezone.utc
        ).isoformat(),
    }

    temp_manifest.write_text(
        json.dumps(manifest, indent=2),
        encoding="utf-8",
    )

    # Publish the manifest last.
    # It identifies the completed artifact set.

    temp_vectors.replace(VECTOR_PATH)

    temp_index.replace(INDEX_PATH)

    temp_manifest.replace(MANIFEST_PATH)

    print("\n" + "=" * 70)
    print("EMBEDDING GENERATION SUMMARY")
    print("=" * 70)

    print("Total vectors:", total)
    print("Vector shape:", vectors.shape)
    print("Data type:", vectors.dtype)

    print(
        f"Encoding time: {elapsed / 60:.2f} minutes"
    )

    print(
        f"Throughput: {total / elapsed:.2f} chunks/sec"
    )

    print(
        f"Vector file size: "
        f"{VECTOR_PATH.stat().st_size / 1024**2:.2f} MiB"
    )

    print("\nArtifacts generated:")
    print(VECTOR_PATH)
    print(INDEX_PATH)
    print(MANIFEST_PATH)

    print("\nFULL CORPUS EMBEDDING GENERATION PASSED")


if __name__ == "__main__":
    main()
