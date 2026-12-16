from ..ai_schemas import Answer, RetrievedChunk
from ..structured import generate_structured
from .client import chat
from .model_output import ModelAnswer
from .prompts import SYSTEM_PROMPT, build_user_prompt
from .verify import build_citations, markers_consistent

NO_SUPPORT = "I couldn't find support for an answer in your documents."


def refusal(reason: str) -> Answer:
    return Answer(answer=NO_SUPPORT, citations=[], supported=False, refusal_reason=reason)


def call_model(prompt: str) -> str:
    return chat(
        [{"role": "system", "content": SYSTEM_PROMPT}, {"role": "user", "content": prompt}],
        json_mode=True,
    )


def answer_with_llm(question: str, chunks: list[RetrievedChunk], call_llm=None) -> Answer:
    call = call_llm or call_model
    prompt = build_user_prompt(question, chunks)
    try:
        result = generate_structured(call, prompt, ModelAnswer)
    except Exception:
        return refusal("model_error")
    if not result.supported:
        return refusal(result.refusal_reason or "insufficient_evidence")
    citations = build_citations(result.citations, chunks)
    if not citations or not markers_consistent(result.answer, citations):
        return refusal("unverified_citations")
    return Answer(answer=result.answer, citations=citations, supported=True)