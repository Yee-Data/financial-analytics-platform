from fastapi import FastAPI
from fastapi.encoders import jsonable_encoder

from rag.retrieval.models import RetrievalRequest
from rag.generation.service import ask_financial_question


app = FastAPI(
    title="Financial Document Copilot API",
    description="Grounded financial analysis using SEC filing evidence.",
    version="0.1.0",
)


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "service": "financial-document-copilot",
    }


@app.post("/api/v1/financial/ask")
def ask_financial(request: RetrievalRequest):

    result = ask_financial_question(request)

    return jsonable_encoder(result)