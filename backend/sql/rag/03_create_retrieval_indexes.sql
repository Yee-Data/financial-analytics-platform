BEGIN;

-- 1. Semantic vector search index

CREATE INDEX IF NOT EXISTS idx_chunks_embedding_hnsw
ON rag.chunks
USING hnsw (
    embedding extensions.vector_cosine_ops
)
WITH (
    m = 16,
    ef_construction = 64
);


-- 2. Full-text keyword search index

CREATE INDEX IF NOT EXISTS idx_chunks_search_vector_gin
ON rag.chunks
USING gin (search_vector);


-- 3. Section-based metadata filtering

CREATE INDEX IF NOT EXISTS idx_documents_section
ON rag.documents (section);


-- 4. Refresh PostgreSQL planner statistics

ANALYZE rag.documents;
ANALYZE rag.chunks;

COMMIT;