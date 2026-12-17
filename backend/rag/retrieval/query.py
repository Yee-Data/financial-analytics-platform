import re

from rag.retrieval.models import RetrievalFilters


STOP_WORDS = {
    "what", "which", "who", "when", "where",
    "why", "how", "does", "do", "did",
    "is", "are", "was", "were", "the",
    "a", "an", "of", "in", "on", "at",
    "to", "for", "from", "with", "and",
    "or", "by", "as", "it", "its",
    "their", "they", "has", "have", "had",
    "can", "could", "would", "should",
    "please", "tell", "me", "about",
    "explain", "describe", "discuss",
    "face", "faces", "s",
    "disclose", "discloses", "disclosed", "disclosing",
}


COMPANY_ALIASES = {
    "AAPL": {"apple", "aapl"},
    "MSFT": {"microsoft", "msft"},
    "NVDA": {"nvidia", "nvda"},
    "AMZN": {"amazon", "amzn"},
    "GOOGL": {"alphabet", "google", "googl"},
}


def prepare_keyword_query(
    query: str,
    filters: RetrievalFilters,
) -> str:

    tokens = re.findall(
        r"[A-Za-z0-9]+",
        query.lower(),
    )

    excluded = set(STOP_WORDS)

    if filters.ticker:

        excluded.update(
            COMPANY_ALIASES.get(
                filters.ticker,
                set(),
            )
        )

        excluded.add(
            filters.ticker.lower()
        )

    terms = []
    seen = set()

    for token in tokens:

        if token in excluded:
            continue

        if token.isdigit():
            continue

        if len(token) < 2:
            continue

        if token in seen:
            continue

        seen.add(token)
        terms.append(token)

    if not terms:
        return ""

    # Remove generic plural risk terminology only
    # when more specific search terms are available.

    focused_terms = [
        term for term in terms
        if term != "risks"
    ]

    known_company_terms = {
        alias
        for aliases in COMPANY_ALIASES.values()
        for alias in aliases
    }

    has_specific_topic = any(
        term not in known_company_terms
        for term in focused_terms
    )

    if has_specific_topic:
        terms = focused_terms

    return " OR ".join(terms)