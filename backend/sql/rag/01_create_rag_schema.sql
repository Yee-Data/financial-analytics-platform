BEGIN;

-- =========================================================
-- 1. PRIVATE RAG SCHEMA
-- =========================================================

CREATE SCHEMA IF NOT EXISTS rag;

REVOKE ALL ON SCHEMA rag
FROM PUBLIC, anon, authenticated;


-- =========================================================
-- 2. DOCUMENT TABLE
-- =========================================================

CREATE TABLE rag.documents (

    document_id TEXT PRIMARY KEY,

    filing_id INTEGER NOT NULL,

    section VARCHAR(5) NOT NULL,

    section_name TEXT NOT NULL,

    section_title TEXT NOT NULL,

    content TEXT NOT NULL,

    paragraph_count INTEGER NOT NULL,

    word_count INTEGER NOT NULL,

    character_count INTEGER NOT NULL,

    content_hash CHAR(64) NOT NULL,

    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CONSTRAINT fk_documents_filing
        FOREIGN KEY (filing_id)
        REFERENCES analytics.dim_filing(filing_id)
        ON DELETE RESTRICT,

    CONSTRAINT uq_documents_filing_section
        UNIQUE (filing_id, section),

    CONSTRAINT ck_documents_valid_section
        CHECK (section IN ('1', '1A', '7', '7A')),

    CONSTRAINT ck_documents_nonempty_content
        CHECK (LENGTH(TRIM(content)) > 0),

    CONSTRAINT ck_documents_positive_counts
        CHECK (
            paragraph_count > 0
            AND word_count > 0
            AND character_count > 0
        ),

    CONSTRAINT ck_documents_character_count
        CHECK (character_count = CHAR_LENGTH(content)),

    CONSTRAINT ck_documents_hash
        CHECK (content_hash ~ '^[a-f0-9]{64}$')
);


-- =========================================================
-- 3. CHUNK AND EMBEDDING TABLE
-- =========================================================

CREATE TABLE rag.chunks (

    chunk_id UUID PRIMARY KEY,

    document_id TEXT NOT NULL,

    chunk_index INTEGER NOT NULL,

    content TEXT NOT NULL,

    token_count INTEGER NOT NULL,

    character_count INTEGER NOT NULL,

    start_char INTEGER NOT NULL,

    end_char INTEGER NOT NULL,

    start_token INTEGER NOT NULL,

    end_token INTEGER NOT NULL,

    content_hash CHAR(64) NOT NULL,

    embedding extensions.vector(384) NOT NULL,

    embedding_model TEXT NOT NULL,

    embedding_version TEXT NOT NULL,

    chunking_version TEXT NOT NULL,

    search_vector TSVECTOR
        GENERATED ALWAYS AS (
            TO_TSVECTOR('english'::regconfig, content)
        ) STORED,

    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CONSTRAINT fk_chunks_document
        FOREIGN KEY (document_id)
        REFERENCES rag.documents(document_id)
        ON DELETE CASCADE,

    CONSTRAINT uq_chunks_document_index
        UNIQUE (document_id, chunk_index),

    CONSTRAINT ck_chunks_valid_index
        CHECK (chunk_index >= 0),

    CONSTRAINT ck_chunks_token_limit
        CHECK (token_count BETWEEN 1 AND 384),

    CONSTRAINT ck_chunks_nonempty_content
        CHECK (LENGTH(TRIM(content)) > 0),

    CONSTRAINT ck_chunks_character_count
        CHECK (
            character_count > 0
            AND character_count = CHAR_LENGTH(content)
        ),

    CONSTRAINT ck_chunks_character_offsets
        CHECK (
            start_char >= 0
            AND end_char > start_char
            AND end_char - start_char = character_count
        ),

    CONSTRAINT ck_chunks_token_offsets
        CHECK (
            start_token >= 0
            AND end_token > start_token
        ),

    CONSTRAINT ck_chunks_hash
        CHECK (content_hash ~ '^[a-f0-9]{64}$'),

    CONSTRAINT ck_chunks_embedding_model
        CHECK (
            embedding_model = 'BAAI/bge-small-en-v1.5'
        ),

    CONSTRAINT ck_chunks_embedding_norm
        CHECK (
            ABS(extensions.vector_norm(embedding) - 1.0)
            <= 0.0001
        )
);


-- =========================================================
-- 4. SECURITY
-- =========================================================

ALTER TABLE rag.documents ENABLE ROW LEVEL SECURITY;

ALTER TABLE rag.chunks ENABLE ROW LEVEL SECURITY;

REVOKE ALL ON ALL TABLES IN SCHEMA rag
FROM PUBLIC, anon, authenticated;

COMMIT;