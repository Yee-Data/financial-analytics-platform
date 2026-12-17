import json

from dataclasses import dataclass


MAX_PASSAGES = 5
MAX_CONTEXT_CHARS = 8000


@dataclass(frozen=True)
class EvidencePassage:

    chunk_id: str
    ticker: str
    fiscal_year: int
    section_name: str
    content: str
    source_url: str


@dataclass(frozen=True)
class EvidenceSource:

    source_id: str
    passage: EvidencePassage


@dataclass(frozen=True)
class EvidenceContext:

    context: str
    sources: tuple
    omitted_chunk_ids: tuple

    @property
    def source_count(self):
        return len(self.sources)

    @property
    def character_count(self):
        return len(self.context)


def validate_passage(passage):

    required_values = [
        passage.chunk_id,
        passage.ticker,
        passage.section_name,
        passage.content,
        passage.source_url,
    ]

    if any(
        not isinstance(value, str)
        or not value.strip()
        for value in required_values
    ):
        raise ValueError(
            "Evidence passage contains missing metadata or content"
        )

    if not isinstance(passage.fiscal_year, int):
        raise ValueError("Invalid fiscal year")


def serialize_sources(sources):

    records = []

    for source in sources:

        passage = source.passage

        records.append({
            "source_id": source.source_id,
            "ticker": passage.ticker,
            "fiscal_year": passage.fiscal_year,
            "section": passage.section_name,
            "content": passage.content,
        })

    return json.dumps(
        records,
        ensure_ascii=False,
        separators=(",", ":"),
    )


def build_evidence_context(
    passages,
    max_passages=MAX_PASSAGES,
    max_context_chars=MAX_CONTEXT_CHARS,
):

    if max_passages <= 0:
        raise ValueError("max_passages must be positive")

    if max_context_chars < 2:
        raise ValueError("Invalid context budget")

    sources = []
    seen_chunks = set()
    omitted_chunks = []

    for passage in passages:

        validate_passage(passage)

        if passage.chunk_id in seen_chunks:
            continue

        seen_chunks.add(passage.chunk_id)

        if len(sources) >= max_passages:

            omitted_chunks.append(passage.chunk_id)

            continue

        source = EvidenceSource(
            source_id=f"S{len(sources) + 1}",
            passage=passage,
        )

        candidate_sources = [
            *sources,
            source,
        ]

        candidate_context = serialize_sources(
            candidate_sources
        )

        if len(candidate_context) > max_context_chars:

            omitted_chunks.append(passage.chunk_id)

            continue

        sources.append(source)

    context = serialize_sources(sources)

    return EvidenceContext(
        context=context,
        sources=tuple(sources),
        omitted_chunk_ids=tuple(omitted_chunks),
    )