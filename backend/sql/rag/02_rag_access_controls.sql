BEGIN;

-- =========================================================
-- 1. CREATE RESTRICTED DATABASE ROLES
-- =========================================================

CREATE ROLE rag_writer
    LOGIN
    NOSUPERUSER
    NOCREATEDB
    NOCREATEROLE
    NOREPLICATION
    NOBYPASSRLS;

CREATE ROLE rag_reader
    LOGIN
    NOSUPERUSER
    NOCREATEDB
    NOCREATEROLE
    NOREPLICATION
    NOBYPASSRLS;


-- =========================================================
-- 2. DATABASE AND SCHEMA ACCESS
-- =========================================================

GRANT CONNECT ON DATABASE postgres
TO rag_writer, rag_reader;

GRANT USAGE ON SCHEMA rag
TO rag_writer, rag_reader;

GRANT USAGE ON SCHEMA analytics
TO rag_writer, rag_reader;

GRANT USAGE ON SCHEMA extensions
TO rag_writer, rag_reader;


-- =========================================================
-- 3. INGESTION ROLE PERMISSIONS
-- =========================================================

GRANT SELECT, INSERT, UPDATE
ON rag.documents, rag.chunks
TO rag_writer;

GRANT SELECT
ON analytics.dim_filing
TO rag_writer;


-- =========================================================
-- 4. RETRIEVAL ROLE PERMISSIONS
-- =========================================================

GRANT SELECT
ON rag.documents, rag.chunks
TO rag_reader;

GRANT SELECT
ON analytics.dim_company, analytics.dim_filing
TO rag_reader;


-- =========================================================
-- 5. ROW-LEVEL SECURITY POLICIES
-- =========================================================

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

CREATE POLICY documents_reader_select
ON rag.documents
FOR SELECT TO rag_reader
USING (true);

CREATE POLICY chunks_reader_select
ON rag.chunks
FOR SELECT TO rag_reader
USING (true);


-- =========================================================
-- 6. CONNECTION SAFETY
-- =========================================================

ALTER ROLE rag_reader
SET default_transaction_read_only = on;

ALTER ROLE rag_reader
SET statement_timeout = '30s';

ALTER ROLE rag_writer
SET statement_timeout = '120s';

COMMIT;