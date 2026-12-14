
from sentence_transformers import SentenceTransformer

MODEL_NAME = "BAAI/bge-small-en-v1.5"

print("Loading embedding model...")

model = SentenceTransformer(
    MODEL_NAME,
    device="cpu"
)

texts = [
    "Apple reported strong revenue growth.",
    "The company's annual sales increased.",
    "The company faces cybersecurity risks."
]

embeddings = model.encode(
    texts,
    normalize_embeddings=True
)

print("\nModel:", MODEL_NAME)
print("Embedding shape:", embeddings.shape)
print("Embedding dimensions:", embeddings.shape[1])

print("\nFirst 10 vector values:")
print(embeddings[0][:10])

similarity = embeddings @ embeddings.T

print("\nCosine similarity matrix:")
print(similarity)

assert embeddings.shape == (3, 384)

print("\nEmbedding dimension test PASSED.")
