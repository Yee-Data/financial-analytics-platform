BEGIN;

-- 1. CREATE ROLES IF MISSING

DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_roles
        WHERE rolname = 'rag_writer'
    ) THEN
        CREATE ROLE rag_writer
            LOGIN
            NOSUPERUSER
            NOCREATEDB
            NOCREATEROLE
            NOREPLICATION
            NOBYPASSRLS;
    END IF;

    IF NOT EXISTS (
        SELECT 1 FROM pg_roles
        WHERE rolname = 'rag_reader'
    ) THEN
        CREATE ROLE rag_reader
            LOGIN
            NOSUPERUSER
            NOCREATEDB
            NOCREATEROLE
            NOREPLICATION
            NOBYPASSRLS;
    END IF;
END
$$;


-- 2. DATABASE AND SCHEMA ACCESS

GRANT CONNECT ON DATABASE postgres
TO rag_writer, rag_reader;

GRANT USAGE ON SCHEMA rag, analytics, extensions
TO rag_writer, rag_reader;


-- 3. RESET RAG TABLE PERMISSIONS

REVOKE ALL ON rag.documents, rag.chunks
FROM rag_writer, rag_reader;


-- 4. WRITER PERMISSIONS

GRANT SELECT, INSERT, UPDATE
ON rag.documents, rag.chunks
TO rag_writer;

GRANT SELECT
ON analytics.dim_filing
TO rag_writer;


-- 5. READER PERMISSIONS

GRANT SELECT
ON rag.documents, rag.chunks
TO rag_reader;

GRANT SELECT
ON analytics.dim_company, analytics.dim_filing
TO rag_reader;


-- 6. ENABLE ROW-LEVEL SECURITY

ALTER TABLE rag.documents ENABLE ROW LEVEL SECURITY;
ALTER TABLE rag.chunks ENABLE ROW LEVEL SECURITY;


-- 7. REMOVE PREVIOUS POLICIES IF PRESENT

DROP POLICY IF EXISTS documents_writer_select
ON rag.documents;

DROP POLICY IF EXISTS documents_writer_insert
ON rag.documents;

DROP POLICY IF EXISTS documents_writer_update
ON rag.documents;

DROP POLICY IF EXISTS documents_reader_select
ON rag.documents;

DROP POLICY IF EXISTS chunks_writer_select
ON rag.chunks;

DROP POLICY IF EXISTS chunks_writer_insert
ON rag.chunks;

DROP POLICY IF EXISTS chunks_writer_update
ON rag.chunks;

DROP POLICY IF EXISTS chunks_reader_select
ON rag.chunks;


-- 8. DOCUMENT POLICIES

CREATE POLICY documents_writer_select
ON rag.documents
FOR SELECT TO rag_writer
USING (true);

CREATE POLICY documents_writer_insert
ON rag.documents
FOR INSERT TO rag_writer
WITH CHECK (true);

CREATE POLICY documents_writer_update
ON rag.documents
FOR UPDATE TO rag_writer
USING (true)
WITH CHECK (true);

CREATE POLICY documents_reader_select
ON rag.documents
FOR SELECT TO rag_reader
USING (true);


-- 9. CHUNK POLICIES

CREATE POLICY chunks_writer_select
ON rag.chunks
FOR SELECT TO rag_writer
USING (true);

CREATE POLICY chunks_writer_insert
ON rag.chunks
FOR INSERT TO rag_writer
WITH CHECK (true);

CREATE POLICY chunks_writer_update
ON rag.chunks
FOR UPDATE TO rag_writer
USING (true)
WITH CHECK (true);

CREATE POLICY chunks_reader_select
ON rag.chunks
FOR SELECT TO rag_reader
USING (true);


-- 10. CONNECTION SAFETY

ALTER ROLE rag_reader
SET default_transaction_read_only = on;

ALTER ROLE rag_reader
SET statement_timeout = '30s';

ALTER ROLE rag_writer
SET statement_timeout = '120s';

COMMIT;