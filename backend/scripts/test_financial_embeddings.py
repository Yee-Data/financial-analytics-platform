
import time

import numpy as np

from rag.embeddings.encoder import (
    encode_passages,
    encode_query,
)


passages = [
    "Microsoft faces cybersecurity threats, "
    "data breaches and information security risks.",

    "Apple generates revenue through iPhone, "
    "Mac, iPad and services sales.",

    "Amazon invests heavily in data centers "
    "and logistics infrastructure.",

    "NVIDIA develops accelerated computing "
    "platforms and graphics processing units.",

    "Alphabet generates advertising revenue "
    "through Google Search and YouTube.",
]


query = (
    "What cybersecurity risks does Microsoft face?"
)


print("=" * 65)
print("FINANCIAL EMBEDDING SMOKE TEST")
print("=" * 65)


start = time.perf_counter()

vectors = encode_passages(passages)

elapsed = time.perf_counter() - start

query_vector = encode_query(query)

scores = vectors @ query_vector

ranking = np.argsort(scores)[::-1]


print("Passage vector shape:", vectors.shape)
print("Query vector shape:", query_vector.shape)
print("Vector data type:", vectors.dtype)

print(
    "Vector norms:",
    np.linalg.norm(vectors, axis=1),
)

print(
    f"Initial encoding time: {elapsed:.2f} seconds"
)


print("\nQUERY:", query)

print("\nRETRIEVAL RANKING")

for rank, index in enumerate(ranking, start=1):

    print(
        f"\nRank {rank} | "
        f"Similarity: {scores[index]:.4f}"
    )

    print(passages[index])


assert vectors.shape == (5, 384)

assert query_vector.shape == (384,)

assert np.isfinite(vectors).all()

assert np.allclose(
    np.linalg.norm(vectors, axis=1),
    1.0,
    atol=1e-5,
)

assert np.isclose(
    np.linalg.norm(query_vector),
    1.0,
    atol=1e-5,
)

assert ranking[0] == 0, (
    "Expected Microsoft cybersecurity passage "
    "to rank first"
)


print("\nALL FINANCIAL EMBEDDING CHECKS PASSED")
