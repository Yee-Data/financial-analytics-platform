from rag.retrieval.models import (
    RetrievalRequest,
    RetrievalFilters,
)


QUESTION_GROUPS = {

    "business_strategy": [

        (
            "AAPL",
            "How does Apple generate revenue "
            "from its products and services?",
        ),

        (
            "MSFT",
            "What are Microsoft's primary "
            "business segments and revenue drivers?",
        ),

        (
            "NVDA",
            "How does NVIDIA's accelerated "
            "computing business create value?",
        ),

        (
            "AMZN",
            "What role does AWS play in "
            "Amazon's business model?",
        ),

        (
            "GOOGL",
            "How does Alphabet monetize "
            "its advertising business?",
        ),
    ],

    "financial_performance": [

        (
            "AAPL",
            "What factors contributed to "
            "changes in Apple's net sales?",
        ),

        (
            "MSFT",
            "What drove Microsoft's cloud "
            "revenue growth?",
        ),

        (
            "NVDA",
            "What factors contributed to "
            "NVIDIA's Data Center revenue growth?",
        ),

        (
            "AMZN",
            "What factors influenced "
            "Amazon's operating income?",
        ),

        (
            "GOOGL",
            "What drove changes in "
            "Alphabet's advertising revenue?",
        ),
    ],

    "risk_factors": [

        (
            "AAPL",
            "What supply chain and manufacturing "
            "risks does Apple face?",
        ),

        (
            "MSFT",
            "What cybersecurity risks "
            "does Microsoft face?",
        ),

        (
            "NVDA",
            "How do export controls "
            "affect NVIDIA's business?",
        ),

        (
            "AMZN",
            "What regulatory and legal "
            "risks does Amazon face?",
        ),

        (
            "GOOGL",
            "What antitrust and regulatory "
            "risks does Alphabet disclose?",
        ),
    ],

    "cash_flow_and_investment": [

        (
            "AAPL",
            "What are Apple's major uses "
            "of cash and capital resources?",
        ),

        (
            "MSFT",
            "What drives Microsoft's investment "
            "in cloud infrastructure and data centers?",
        ),

        (
            "NVDA",
            "What are NVIDIA's major "
            "capital investment priorities?",
        ),

        (
            "AMZN",
            "What drives Amazon's "
            "capital expenditure requirements?",
        ),

        (
            "GOOGL",
            "Why is Alphabet investing "
            "in technical infrastructure?",
        ),
    ],

    "competitive_and_market_conditions": [

        (
            "AAPL",
            "What competitive pressures "
            "affect Apple's products and services?",
        ),

        (
            "MSFT",
            "What competitive challenges "
            "does Microsoft's cloud business face?",
        ),

        (
            "NVDA",
            "What competitive risks "
            "affect NVIDIA's semiconductor business?",
        ),

        (
            "AMZN",
            "How does competition affect "
            "Amazon's retail and cloud businesses?",
        ),

        (
            "GOOGL",
            "What competitive threats "
            "affect Alphabet's search business?",
        ),
    ],
}


def build_evaluation_questions():

    questions = []

    for category, entries in QUESTION_GROUPS.items():

        for ticker, question in entries:

            question_id = (
                f"RQ{len(questions) + 1:03d}"
            )

            request = RetrievalRequest(
                query=question,
                filters=RetrievalFilters(
                    ticker=ticker,
                    fiscal_year=2025,
                ),
                top_k=5,
            )

            questions.append({
                "question_id": question_id,
                "category": category,
                "request": request.model_dump(
                    mode="json"
                ),
            })

    return questions