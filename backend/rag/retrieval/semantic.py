import json
from time import perf_counter

from sqlalchemy import text

from rag.config import HNSW_EF_SEARCH
from rag.database import get_reader_engine
from rag.embeddings.encoder import encode_query
from rag.retrieval.filters import build_metadata_filters

from rag.retrieval.models import (
    RetrievalRequest,
    RetrievedChunk,
    RetrievalResponse,
)


SELECT_COLUMNS = """
    c.chunk_id,
    c.document_id,
    c.chunk_index,
    co.ticker,
    co.company_name,
    f.fiscal_year,
    d.section,
    d.section_name,
    f.accession_number,
    f.filing_date,
    f.report_date,
    f.source_url,
    c.content,
    c.token_count,
    c.start_char,
    c.end_char
"""


FROM_CLAUSE = """
FROM rag.chunks AS c

JOIN rag.documents AS d
    ON c.document_id = d.document_id

JOIN analytics.dim_filing AS f
    ON d.filing_id = f.filing_id

JOIN analytics.dim_company AS co
    ON f.company_id = co.company_id
"""


VECTOR_DISTANCE = """
embedding OPERATOR(extensions.<=>)
CAST(:query_vector AS extensions.vector(384))
"""


def build_exact_query(where_clause):

    return f"""
    WITH candidates AS MATERIALIZED (

        SELECT
            {SELECT_COLUMNS},
            c.embedding

        {FROM_CLAUSE}

        {where_clause}
    )

    SELECT
        candidates.*,
        {VECTOR_DISTANCE} AS cosine_distance

    FROM candidates

    ORDER BY cosine_distance, chunk_id

    LIMIT :top_k
    """


def build_hnsw_query():

    return f"""
    WITH nearest AS MATERIALIZED (

        SELECT
            chunk_id,
            {VECTOR_DISTANCE} AS cosine_distance

        FROM rag.chunks

        ORDER BY cosine_distance

        LIMIT :top_k
    )

    SELECT
        {SELECT_COLUMNS},
        nearest.cosine_distance

    {FROM_CLAUSE}

    JOIN nearest
        ON c.chunk_id = nearest.chunk_id

    ORDER BY
        nearest.cosine_distance,
        c.chunk_id
    """


def semantic_search(
    request: RetrievalRequest,
) -> RetrievalResponse:

    started_at = perf_counter()

    embedding = encode_query(request.query)

    query_vector = json.dumps(
        embedding.reshape(-1).tolist(),
        separators=(",", ":"),
        allow_nan=False,
    )

    where_clause, parameters = (
        build_metadata_filters(request.filters)
    )

    parameters.update({
        "query_vector": query_vector,
        "top_k": request.top_k,
    })

    engine = get_reader_engine()

    with engine.begin() as connection:

        if request.filters.has_filters:

            query = build_exact_query(where_clause)

        else:

            connection.execute(
                text("""
                    SELECT set_config(
                        'hnsw.ef_search',
                        :ef_search,
                        true
                    )
                """),
                {
                    "ef_search": str(
                        max(
                            HNSW_EF_SEARCH,
                            request.top_k,
                        )
                    )
                },
            )

            query = build_hnsw_query()

        rows = connection.execute(
            text(query),
            parameters,
        ).mappings().all()

    results = []

    for rank, row in enumerate(rows, start=1):

        record = dict(row)

        record.pop("embedding", None)

        record["semantic_rank"] = rank

        results.append(
            RetrievedChunk.model_validate(record)
        )

    return RetrievalResponse(
        query=request.query,
        filters=request.filters,
        mode="semantic",
        results=results,
        execution_ms=(
            perf_counter() - started_at
        ) * 1000,
    )