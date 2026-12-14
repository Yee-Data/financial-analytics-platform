
import json
import hashlib
import random

import numpy as np

from rag.config import (
    EMBEDDING_MODEL,
    EMBEDDING_DIMENSIONS,
    EMBEDDING_VERSION,
    EMBEDDING_NORMALIZE,
)

from rag.embeddings.encoder import encode_passages


def file_hash(path):

    digest = hashlib.sha256()

    with path.open("rb") as file:

        for block in iter(
            lambda: file.read(1024 * 1024),
            b"",
        ):
            digest.update(block)

    return digest.hexdigest()


def read_jsonl(path):

    with path.open(encoding="utf-8") as file:

        return [
            json.loads(line)
            for line in file
            if line.strip()
        ]


def validate_embedding_artifacts(
    chunks_path,
    embedding_dir,
):

    results = []

    def check(
        check_id,
        condition,
        message,
        severity="ERROR",
    ):

        status = "PASS"

        if not condition:
            status = (
                "WARN"
                if severity == "WARNING"
                else "FAIL"
            )

        results.append({
            "check_id": check_id,
            "severity": severity,
            "status": status,
            "message": message,
        })

    vector_path = (
        embedding_dir / "embeddings.npy"
    )

    index_path = (
        embedding_dir / "embedding_index.jsonl"
    )

    manifest_path = (
        embedding_dir / "embedding_manifest.json"
    )

    required_paths = [
        chunks_path,
        vector_path,
        index_path,
        manifest_path,
    ]

    files_exist = all(
        path.is_file()
        for path in required_paths
    )

    check(
        "EV01",
        files_exist,
        "All required artifacts exist",
    )

    if not files_exist:
        return results

    manifest = json.loads(
        manifest_path.read_text(
            encoding="utf-8"
        )
    )

    check(
        "EV02",
        file_hash(chunks_path)
        == manifest["source_chunks_sha256"],
        "Source dataset checksum",
    )

    check(
        "EV03",
        file_hash(vector_path)
        == manifest["embeddings_sha256"],
        "Vector artifact checksum",
    )

    check(
        "EV04",
        file_hash(index_path)
        == manifest["index_sha256"],
        "Index artifact checksum",
    )

    check(
        "EV05",
        manifest["embedding_model"]
        == EMBEDDING_MODEL
        and manifest["embedding_version"]
        == EMBEDDING_VERSION
        and manifest["dimensions"]
        == EMBEDDING_DIMENSIONS
        and manifest["normalized"]
        == EMBEDDING_NORMALIZE,
        "Embedding configuration consistency",
    )

    chunks = read_jsonl(chunks_path)

    index = read_jsonl(index_path)

    vectors = np.load(
        vector_path,
        allow_pickle=False,
    )

    expected_count = len(chunks)

    valid_count = (
        vectors.ndim == 2
        and expected_count > 0
        and len(vectors)
        == len(index)
        == expected_count
        == manifest["vector_count"]
    )

    check(
        "EV06",
        valid_count,
        "Vector count consistency",
    )

    valid_shape = (
        vectors.shape
        == (
            expected_count,
            EMBEDDING_DIMENSIONS,
        )
    )

    check(
        "EV07",
        valid_shape,
        f"Vector matrix shape: {vectors.shape}",
    )

    check(
        "EV08",
        vectors.dtype == np.float32,
        f"Vector dtype: {vectors.dtype}",
    )

    finite = np.isfinite(vectors).all()

    check(
        "EV09",
        finite,
        "All numerical values are finite",
    )

    if not valid_count or not valid_shape or not finite:
        return results

    norms = np.linalg.norm(
        vectors,
        axis=1,
    )

    check(
        "EV10",
        np.allclose(
            norms,
            1.0,
            atol=1e-5,
        ),
        (
            f"Vector norms: "
            f"min={norms.min():.8f}, "
            f"max={norms.max():.8f}"
        ),
    )

    check(
        "EV11",
        [
            item["vector_row"]
            for item in index
        ] == list(range(expected_count)),
        "Sequential vector row indices",
    )

    ids = [
        item["chunk_id"]
        for item in index
    ]

    check(
        "EV12",
        len(ids) == len(set(ids)),
        "Unique chunk identifiers",
    )

    fields = [
        "chunk_id",
        "document_id",
        "ticker",
        "fiscal_year",
        "section",
        "content_hash",
    ]

    for row, (chunk, item) in enumerate(
        zip(chunks, index)
    ):

        check(
            "EV13",
            all(
                chunk[field] == item[field]
                for field in fields
            ),
            f"Metadata alignment at row {row}",
        )

        actual_hash = hashlib.sha256(
            chunk["text"].encode("utf-8")
        ).hexdigest()

        check(
            "EV14",
            actual_hash == item["content_hash"],
            f"Content integrity at row {row}",
        )

    # Identical passages may legitimately
    # produce identical embeddings.

    vector_hashes = {}

    suspicious_duplicates = 0

    for row, vector in enumerate(vectors):

        digest = hashlib.sha256(
            vector.tobytes()
        ).hexdigest()

        content_hash = index[row]["content_hash"]

        if digest in vector_hashes:

            if vector_hashes[digest] != content_hash:
                suspicious_duplicates += 1

        else:

            vector_hashes[digest] = content_hash

    check(
        "EV15",
        suspicious_duplicates == 0,
        (
            "Exact duplicate vectors with "
            f"different content: "
            f"{suspicious_duplicates}"
        ),
        severity="WARNING",
    )

    # Independently regenerate 20 sampled
    # embeddings and compare with saved vectors.

    rng = random.Random(42)

    sampled_rows = rng.sample(
        range(expected_count),
        min(20, expected_count),
    )

    sampled_texts = [
        chunks[row]["text"]
        for row in sampled_rows
    ]

    regenerated = encode_passages(
        sampled_texts
    )

    for position, row in enumerate(sampled_rows):

        similarity = float(
            regenerated[position] @ vectors[row]
        )

        check(
            "EV16",
            similarity >= 0.99999,
            (
                f"Reproducibility row {row}: "
                f"{similarity:.8f}"
            ),
        )

    return results
