import re

from ..ai_schemas import Citation, RetrievedChunk
from .model_output import ModelCitation


def build_citations(raw: list[ModelCitation], chunks: list[RetrievedChunk]) -> list[Citation] | None:
    by_id = {c.chunk_id: c for c in chunks}
    citations = []
    for item in raw:
        chunk = by_id.get(item.chunk_id)
        quote = item.quote.strip()
        if chunk is None or not quote:
            return None
        position = chunk.text.find(quote)
        if position == -1:
            return None
        start = chunk.start_offset + position
        citations.append(
            Citation(
                marker=item.marker,
                doc_id=chunk.doc_id,
                chunk_id=chunk.chunk_id,
                page=chunk.page,
                start_offset=start,
                end_offset=start + len(quote),
                quote=quote,
            )
        )
    return citations


def markers_consistent(answer: str, citations: list[Citation]) -> bool:
    used = {int(m) for m in re.findall(r"\[(\d+)\]", answer)}
    return used == {c.marker for c in citations}