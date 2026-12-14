
from functools import lru_cache

import numpy as np

from sentence_transformers import SentenceTransformer

from rag.config import (
    EMBEDDING_MODEL,
    EMBEDDING_DEVICE,
    EMBEDDING_DIMENSIONS,
    EMBEDDING_BATCH_SIZE,
    EMBEDDING_NORMALIZE,
    MODEL_MAX_TOKENS,
    QUERY_INSTRUCTION,
)


@lru_cache(maxsize=1)
def get_embedding_model():

    model = SentenceTransformer(
        EMBEDDING_MODEL,
        device=EMBEDDING_DEVICE,
        local_files_only=True,
    )

    dimensions = (
        model.get_embedding_dimension()
    )

    if dimensions != EMBEDDING_DIMENSIONS:
        raise ValueError(
            f"Unexpected dimensions: {dimensions}"
        )

    if model.max_seq_length != MODEL_MAX_TOKENS:
        raise ValueError(
            f"Unexpected model sequence limit: "
            f"{model.max_seq_length}"
        )

    return model


def validate_vectors(vectors, expected_count):

    expected_shape = (
        expected_count,
        EMBEDDING_DIMENSIONS,
    )

    if vectors.shape != expected_shape:
        raise ValueError(
            f"Expected shape {expected_shape}, "
            f"received {vectors.shape}"
        )

    if vectors.dtype != np.float32:
        raise ValueError(
            "Expected float32 vectors"
        )

    if not np.isfinite(vectors).all():
        raise ValueError(
            "Non-finite embedding values"
        )

    if EMBEDDING_NORMALIZE:

        norms = np.linalg.norm(
            vectors,
            axis=1,
        )

        if not np.allclose(
            norms,
            1.0,
            atol=1e-5,
        ):
            raise ValueError(
                "Embeddings are not normalized"
            )


def encode_passages(
    passages,
    batch_size=EMBEDDING_BATCH_SIZE,
    show_progress=False,
):

    if not passages:
        return np.empty(
            (0, EMBEDDING_DIMENSIONS),
            dtype=np.float32,
        )

    if any(
        not isinstance(text, str)
        or not text.strip()
        for text in passages
    ):
        raise ValueError(
            "Passages must contain nonempty text"
        )

    model = get_embedding_model()

    for text in passages:

        tokens = model.tokenizer.encode(
            text,
            add_special_tokens=True,
            truncation=False,
            verbose=False,
        )

        if len(tokens) > model.max_seq_length:
            raise ValueError(
                "Embedding input exceeds token limit"
            )

    vectors = model.encode(
        passages,
        batch_size=batch_size,
        normalize_embeddings=EMBEDDING_NORMALIZE,
        convert_to_numpy=True,
        show_progress_bar=show_progress,
    )

    vectors = np.asarray(
        vectors,
        dtype=np.float32,
    )

    validate_vectors(
        vectors,
        expected_count=len(passages),
    )

    return vectors


def encode_query(query):

    if not isinstance(query, str) or not query.strip():
        raise ValueError(
            "Query cannot be empty"
        )

    instructed_query = (
        QUERY_INSTRUCTION + query.strip()
    )

    return encode_passages(
        [instructed_query]
    )[0]
