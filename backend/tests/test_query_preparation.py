from rag.retrieval.models import RetrievalFilters

from rag.retrieval.query import (
    prepare_keyword_query,
)


def test_question_preparation():

    result = prepare_keyword_query(
        "What cybersecurity risks does Microsoft face?",
        RetrievalFilters(ticker="MSFT"),
    )

    assert result == "cybersecurity"


def test_company_alias_removal():

    result = prepare_keyword_query(
        "How does NVIDIA generate revenue?",
        RetrievalFilters(ticker="NVDA"),
    )

    assert result == "generate OR revenue"


def test_company_preserved_without_filter():

    result = prepare_keyword_query(
        "Microsoft cybersecurity",
        RetrievalFilters(),
    )

    assert result == "microsoft OR cybersecurity"


def test_duplicate_terms():

    result = prepare_keyword_query(
        "Revenue revenue growth growth",
        RetrievalFilters(),
    )

    assert result == "revenue OR growth"


def test_empty_meaningful_terms():

    result = prepare_keyword_query(
        "What is the",
        RetrievalFilters(),
    )

    assert result == ""


def test_punctuation():

    result = prepare_keyword_query(
        "Foreign-exchange exposure?",
        RetrievalFilters(),
    )

    assert result == "foreign OR exchange OR exposure"


def test_numeric_tokens_removed():

    result = prepare_keyword_query(
        "Revenue growth 2025",
        RetrievalFilters(),
    )

    assert result == "revenue OR growth"


def test_possessive_company_name():

    result = prepare_keyword_query(
        "What are Apple's supply chain risks?",
        RetrievalFilters(ticker="AAPL"),
    )

    assert result == "supply OR chain"
def test_specific_regulatory_keywords():

    result = prepare_keyword_query(
        "What antitrust and regulatory risks does Alphabet disclose?",
        RetrievalFilters(ticker="GOOGL"),
    )

    assert result == "antitrust OR regulatory"


def test_generic_risk_query_preserved():

    result = prepare_keyword_query(
        "What risks does Alphabet disclose?",
        RetrievalFilters(ticker="GOOGL"),
    )

    assert result == "risks"


def test_risk_query_without_company_filter():

    result = prepare_keyword_query(
        "Microsoft risks",
        RetrievalFilters(),
    )

    assert result == "microsoft OR risks"


def test_financial_risk_terminology_preserved():

    result = prepare_keyword_query(
        "What is market risk?",
        RetrievalFilters(),
    )

    assert result == "market OR risk"