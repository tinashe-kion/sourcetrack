"""PLACEHOLDER retrieval (simple keyword overlap).
Person 3 replaces the body of retrieve() with hybrid pgvector + full-text search.
Keep the signature and the return type the same."""
import re

from sqlalchemy import select
from sqlalchemy.orm import Session

from .ai_schemas import RetrievedChunk
from .models import Chunk, Document

_STOPWORDS = {"the", "a", "an", "is", "are", "of", "to", "in", "and", "or", "what", "who",
              "how", "why", "when", "does", "do", "for", "on", "with", "this", "that", "it"}


def _tokens(text: str) -> set[str]:
    return {t for t in re.findall(r"\w+", text.lower()) if t not in _STOPWORDS}


def retrieve(
    db: Session, user_id: int, question: str, document_ids: list[int] | None = None, top_k: int = 5
) -> list[RetrievedChunk]:
    q_tokens = _tokens(question)
    if not q_tokens:
        return []
    stmt = (
        select(Chunk, Document.title)
        .join(Document, Document.id == Chunk.document_id)
        .where(Document.owner_id == user_id)
    )
    if document_ids:
        stmt = stmt.where(Document.id.in_(document_ids))
    scored: list[RetrievedChunk] = []
    for chunk, title in db.execute(stmt).all():
        overlap = len(q_tokens & _tokens(chunk.text))
        if overlap:
            scored.append(
                RetrievedChunk(
                    chunk_id=chunk.id, doc_id=chunk.document_id, title=title,
                    page=chunk.page, start_offset=chunk.start_offset, end_offset=chunk.end_offset,
                    text=chunk.text, score=overlap / len(q_tokens),
                )
            )
    scored.sort(key=lambda r: r.score, reverse=True)
    return scored[:top_k]