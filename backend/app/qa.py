from .ai.pipeline import answer_with_llm
from .ai_schemas import Answer, RetrievedChunk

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
    return answer_with_llm(question, good)