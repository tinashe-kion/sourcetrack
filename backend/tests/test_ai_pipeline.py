import json

from app.ai.pipeline import answer_with_llm
from app.ai_schemas import RetrievedChunk

CHUNKS = [
    RetrievedChunk(
        chunk_id=7, doc_id=2, title="Report", page=3,
        start_offset=100, end_offset=131,
        text="The study found a 12% increase.", score=0.9,
    )
]


def reply(**changes):
    base = {
        "supported": True,
        "answer": "Increase of 12% [1].",
        "citations": [{"marker": 1, "chunk_id": 7, "quote": "12% increase"}],
        "refusal_reason": None,
    }
    base.update(changes)
    return lambda prompt: json.dumps(base)


def test_good_answer_is_returned_with_verified_citation():
    result = answer_with_llm("What increase?", CHUNKS, reply())
    assert result.supported is True
    assert result.citations[0].start_offset == 118
    assert result.citations[0].page == 3


def test_model_refusal_is_passed_on():
    result = answer_with_llm(
        "q", CHUNKS,
        reply(supported=False, answer="", citations=[], refusal_reason="insufficient_evidence"),
    )
    assert result.supported is False
    assert result.refusal_reason == "insufficient_evidence"
    assert result.citations == []


def test_invented_quote_becomes_a_refusal():
    bad = [{"marker": 1, "chunk_id": 7, "quote": "a 50% decrease"}]
    result = answer_with_llm("q", CHUNKS, reply(citations=bad))
    assert result.supported is False
    assert result.refusal_reason == "unverified_citations"


def test_answer_without_citations_becomes_a_refusal():
    result = answer_with_llm("q", CHUNKS, reply(citations=[], answer="Increase of 12%."))
    assert result.supported is False


def test_broken_json_becomes_a_refusal():
    result = answer_with_llm("q", CHUNKS, lambda prompt: "not json")
    assert result.supported is False
    assert result.refusal_reason == "model_error"