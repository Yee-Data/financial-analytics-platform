from dataclasses import dataclass

from fastapi.testclient import TestClient

from api import main


client = TestClient(main.app)


@dataclass
class MockFinancialAnswer:
    question: str
    status: str
    answer: str
    sources: tuple
    quality: dict


def valid_request():
    return {
        "query": "What risks does Alphabet disclose?",
        "filters": {
            "ticker": "GOOGL",
            "fiscal_year": 2025,
            "section": None,
        },
        "top_k": 5,
    }


def test_health_endpoint():

    response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_financial_answer_success(monkeypatch):

    def mock_service(request):

        assert request.filters.ticker == "GOOGL"
        assert request.filters.fiscal_year == 2025
        assert request.top_k == 5

        return MockFinancialAnswer(
            question=request.query,
            status="PASSED",
            answer="Alphabet faces regulatory risks [S1].",
            sources=(
                {"source_id": "S1"},
            ),
            quality={"approved": True},
        )

    monkeypatch.setattr(
        main,
        "ask_financial_question",
        mock_service,
    )

    response = client.post(
        "/api/v1/financial/ask",
        json=valid_request(),
    )

    assert response.status_code == 200

    data = response.json()

    assert data["status"] == "PASSED"
    assert data["quality"]["approved"] is True
    assert data["sources"][0]["source_id"] == "S1"


def test_financial_answer_abstention(monkeypatch):

    def mock_service(request):

        return MockFinancialAnswer(
            question=request.query,
            status="ABSTAINED",
            answer="Insufficient filing evidence.",
            sources=(),
            quality={"approved": False},
        )

    monkeypatch.setattr(
        main,
        "ask_financial_question",
        mock_service,
    )

    response = client.post(
        "/api/v1/financial/ask",
        json=valid_request(),
    )

    assert response.status_code == 200

    data = response.json()

    assert data["status"] == "ABSTAINED"
    assert data["sources"] == []
    assert data["quality"]["approved"] is False


def test_invalid_section_rejected(monkeypatch):

    def unexpected_service_call(request):
        raise AssertionError(
            "Invalid requests must not reach the RAG service."
        )

    monkeypatch.setattr(
        main,
        "ask_financial_question",
        unexpected_service_call,
    )

    body = valid_request()
    body["filters"]["section"] = "Risk Factors"

    response = client.post(
        "/api/v1/financial/ask",
        json=body,
    )

    assert response.status_code == 422


def test_missing_query_rejected():

    body = valid_request()
    del body["query"]

    response = client.post(
        "/api/v1/financial/ask",
        json=body,
    )

    assert response.status_code == 422