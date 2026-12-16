import json

from app.ai.summarize import EMPTY_SUMMARY, group_chunks, summarize_document
from app.ai_schemas import RetrievedChunk


def make_chunk(chunk_id, text, start):
    return RetrievedChunk(
        chunk_id=chunk_id, doc_id=2, title="Report", page=1,
        start_offset=start, end_offset=start + len(text), text=text, score=1.0,
    )


A = make_chunk(1, "The study found a 12% increase.", 0)
B = make_chunk(2, "Costs fell by 3% over the same period.", 40)


def fake_llm(prompt):
    if "<parts>" in prompt:
        return json.dumps({"summary": "Combined summary."})
    if 'chunk_id="1"' in prompt:
        finding = {"statement": "Rise of 12%", "chunk_id": 1, "quote": "12% increase"}
        return json.dumps({"summary": "Part one.", "findings": [finding]})
    finding = {"statement": "Costs down 3%", "chunk_id": 2, "quote": "fell by 3%"}
    return json.dumps({"summary": "Part two.", "findings": [finding]})


def test_chunks_are_grouped_by_size():
    assert len(group_chunks([A, B], max_chars=40)) == 2
    assert len(group_chunks([A, B], max_chars=100)) == 1


def test_single_group_summary_has_verified_finding():
    result = summarize_document(2, [A], fake_llm)
    assert result.summary == "Part one."
    citation = result.key_findings[0].citations[0]
    assert citation.start_offset == 18
    assert citation.end_offset == 30


def test_long_document_is_summarized_in_two_steps():
    result = summarize_document(2, [A, B], fake_llm, max_group_chars=40)
    assert result.summary == "Combined summary."
    assert [f.statement for f in result.key_findings] == ["Rise of 12%", "Costs down 3%"]
    assert result.key_findings[1].citations[0].start_offset == 46


def test_invented_finding_is_dropped_but_summary_stays():
    def invented(prompt):
        finding = {"statement": "Profits doubled", "chunk_id": 1, "quote": "profits doubled"}
        return json.dumps({"summary": "Part one.", "findings": [finding]})

    result = summarize_document(2, [A], invented)
    assert result.summary == "Part one."
    assert result.key_findings == []


def test_empty_document_never_calls_the_model():
    def boom(prompt):
        raise AssertionError("model should not be called")

    result = summarize_document(2, [], boom)
    assert result.summary == EMPTY_SUMMARY
    assert result.key_findings == []