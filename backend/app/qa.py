"""PLACEHOLDER Q&A. Person 4 replaces the body of answer_question() with the real
DeepSeek pipeline (inline citations + refusal when sources don't support an answer).
Keep the signature and the Answer return type the same."""
from .ai_schemas import Answer, Citation, RetrievedChunk

MIN_SCORE = 0.3


def answer_question(question: str, chunks: list[RetrievedChunk]) -> Answer:
    good = [c for c in chunks if c.score >= MIN_SCORE]
    if not good:
        return Answer(
            answer="I couldn't find support for an answer in your documents.",
            citations=[],
            supported=False,
            refusal_reason="no_relevant_sources",
        )
    top = good[0]
    citation = Citation(
        marker=1, doc_id=top.doc_id, chunk_id=top.chunk_id, page=top.page,
        start_offset=top.start_offset, end_offset=top.end_offset, quote=top.text[:300],
    )
    return Answer(
        answer=f"Most relevant passage: {top.text[:300]} [1]",
        citations=[citation],
        supported=True,
    )