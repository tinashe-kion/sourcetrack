"""Checks the model's quotes and keeps facts apart from opinions.

The model only says "this chunk, these words". This file checks that the words really are in
that chunk and works out the exact offsets. Anything that fails the check is thrown away, so it
can never be shown to the user as a fact.
"""
import re

from ..ai_schemas import Citation, RetrievedChunk
from ..research_schemas import Evidence, Fact, ModelFact


def find_quote(text: str, quote: str) -> int:
    """Where the quote starts in the text, or -1. Ignores upper/lower case differences."""
    position = text.find(quote)
    if position == -1:
        position = text.lower().find(quote.lower())
    return position


def grounding_label(statement: str, citations: list[Citation]) -> str:
    """direct_quote, paraphrase or synthesis. Worked out by code, not by the model."""
    if len({c.chunk_id for c in citations}) > 1:
        return "synthesis"
    if any(c.quote.lower() in statement.lower() for c in citations):
        return "direct_quote"
    return "paraphrase"


class Grounder:
    """Turns the model's evidence into checked citations with numbers [1], [2], ..."""

    def __init__(self, chunks: list[RetrievedChunk]):
        self.chunks = {c.chunk_id: c for c in chunks}
        self.next_marker = 1
        self.dropped = 0

    def citation(self, chunk_id: int, quote: str, marker: int | None = None) -> Citation | None:
        chunk = self.chunks.get(chunk_id)
        quote = quote.strip().strip('"').strip()
        if chunk is None or not quote:
            return None
        position = find_quote(chunk.text, quote)
        if position == -1:
            return None
        if marker is None:
            marker = self.next_marker
            self.next_marker += 1
        start = chunk.start_offset + position
        return Citation(
            marker=marker,
            doc_id=chunk.doc_id,
            chunk_id=chunk.chunk_id,
            page=chunk.page,
            start_offset=start,
            end_offset=start + len(quote),
            quote=chunk.text[position : position + len(quote)],
        )

    def citations(self, evidence: list[Evidence]) -> list[Citation]:
        result = []
        for item in evidence:
            checked = self.citation(item.chunk_id, item.quote)
            if checked:
                result.append(checked)
        return result

    def fact(self, model_fact: ModelFact) -> Fact | None:
        citations = self.citations(model_fact.evidence)
        if not citations:
            self.dropped += 1
            return None
        return Fact(
            statement=model_fact.statement,
            citations=citations,
            grounding=grounding_label(model_fact.statement, citations),
        )

    def facts(self, model_facts: list[ModelFact]) -> list[Fact]:
        result = []
        for model_fact in model_facts:
            checked = self.fact(model_fact)
            if checked:
                result.append(checked)
        return result


def remove_unknown_markers(text: str, allowed: set[int]) -> str:
    """Delete [n] markers that do not point at a checked citation."""
    return re.sub(r"\[(\d+)\]", lambda m: m.group(0) if int(m.group(1)) in allowed else "", text)
