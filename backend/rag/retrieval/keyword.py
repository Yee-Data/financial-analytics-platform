from time import perf_counter

from sqlalchemy import text

from rag.database import get_reader_engine

from rag.retrieval.filters import (
    build_metadata_filters,
)

from rag.retrieval.models import (
    RetrievalRequest,
    RetrievedChunk,
    RetrievalResponse,
)

from rag.retrieval.semantic import (
    SELECT_COLUMNS,
    FROM_CLAUSE,
)


def build_keyword_query(where_clause):

    keyword_condition = """
        c.search_vector @@ q.search_query
    """

    if where_clause:

        conditions = (
            where_clause
            + " AND "
            + keyword_condition
        )

    else:

        conditions = (
            "WHERE " + keyword_condition
        )

    return f"""
    WITH query_input AS (
        SELECT websearch_to_tsquery(
            'english',
            :query_text
        ) AS search_query
    )

    SELECT
        {SELECT_COLUMNS},

        ts_rank_cd(
            c.search_vector,
            q.search_query
        ) AS keyword_score

    {FROM_CLAUSE}

    CROSS JOIN query_input AS q

    {conditions}

    ORDER BY
        keyword_score DESC,
        c.chunk_id

    LIMIT :top_k
    """


def keyword_search(
    request: RetrievalRequest,
) -> RetrievalResponse:

    started_at = perf_counter()

    where_clause, parameters = (
        build_metadata_filters(
            request.filters
        )
    )

    parameters.update({
        "query_text": request.query,
        "top_k": request.top_k,
    })

    query = build_keyword_query(
        where_clause
    )

    engine = get_reader_engine()

    with engine.begin() as connection:

        rows = connection.execute(
            text(query),
            parameters,
        ).mappings().all()

    results = []

    for rank, row in enumerate(
        rows,
        start=1,
    ):

        record = dict(row)

        record["keyword_rank"] = rank

        results.append(
            RetrievedChunk.model_validate(
                record
            )
        )

    execution_ms = (
        perf_counter() - started_at
    ) * 1000

    return RetrievalResponse(
        query=request.query,
        filters=request.filters,
        mode="keyword",
        results=results,
        execution_ms=execution_ms,
    )