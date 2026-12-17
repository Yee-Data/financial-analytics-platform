from datetime import date
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field, field_validator

from rag.config import (
    MAX_QUERY_LENGTH,
    MAX_RETRIEVAL_TOP_K,
    HYBRID_TOP_K,
)


class RetrievalFilters(BaseModel):

    ticker: str | None = None

    fiscal_year: int | None = Field(
        default=None,
        ge=1900,
        le=2100,
    )

    section: Literal["1", "1A", "7", "7A"] | None = None

    @field_validator("ticker", mode="before")
    @classmethod
    def normalize_ticker(cls, value):

        if isinstance(value, str):

            value = value.strip().upper()

            if not value:
                raise ValueError("Ticker cannot be empty.")

        return value

    @property
    def has_filters(self) -> bool:

        return any(
            value is not None
            for value in (
                self.ticker,
                self.fiscal_year,
                self.section,
            )
        )


class RetrievalRequest(BaseModel):

    query: str = Field(
        min_length=1,
        max_length=MAX_QUERY_LENGTH,
    )

    filters: RetrievalFilters = Field(
        default_factory=RetrievalFilters
    )

    top_k: int = Field(
        default=HYBRID_TOP_K,
        ge=1,
        le=MAX_RETRIEVAL_TOP_K,
    )

    @field_validator("query", mode="before")
    @classmethod
    def normalize_query(cls, value):

        if isinstance(value, str):
            return value.strip()

        return value


class RetrievedChunk(BaseModel):

    chunk_id: UUID

    document_id: str

    chunk_index: int = Field(ge=0)

    ticker: str

    company_name: str

    fiscal_year: int

    section: str

    section_name: str

    accession_number: str

    filing_date: date

    report_date: date

    source_url: str

    content: str = Field(min_length=1)

    token_count: int = Field(ge=1, le=384)

    start_char: int

    end_char: int

    semantic_rank: int | None = Field(
        default=None,
        ge=1,
    )

    keyword_rank: int | None = Field(
        default=None,
        ge=1,
    )

    cosine_distance: float | None = None

    keyword_score: float | None = None

    rrf_score: float | None = None


class RetrievalResponse(BaseModel):

    query: str

    filters: RetrievalFilters

    mode: Literal[
        "semantic",
        "keyword",
        "hybrid",
    ]

    results: list[RetrievedChunk] = Field(
        default_factory=list
    )

    execution_ms: float = Field(ge=0)