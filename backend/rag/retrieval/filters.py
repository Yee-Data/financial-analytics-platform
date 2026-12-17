from rag.retrieval.models import RetrievalFilters


FILTER_COLUMNS = {
    "ticker": "co.ticker",
    "fiscal_year": "f.fiscal_year",
    "section": "d.section",
}


def build_metadata_filters(
    filters: RetrievalFilters,
) -> tuple[str, dict]:

    conditions = []
    parameters = {}

    for field, column in FILTER_COLUMNS.items():

        value = getattr(filters, field)

        if value is not None:

            conditions.append(
                f"{column} = :{field}"
            )

            parameters[field] = value

    where_clause = (
        "WHERE " + " AND ".join(conditions)
        if conditions
        else ""
    )

    return where_clause, parameters