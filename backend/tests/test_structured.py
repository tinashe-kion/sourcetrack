import pytest

from app.ai_schemas import Answer, Summary
from app.structured import extract_json, generate_structured, parse_structured


def test_extract_json_handles_fences_and_chatter():
    assert extract_json('```json\n{"a": 1}\n```') == '{"a": 1}'
    assert extract_json('Sure! Here you go: {"a": 1} Hope that helps.') == '{"a": 1}'
    assert extract_json('{"a": 1}') == '{"a": 1}'


def test_parse_structured_validates_the_shape():
    ok = parse_structured('{"answer": "hi", "supported": true}', Answer)
    assert ok.answer == "hi" and ok.citations == []
    with pytest.raises(ValueError):
        parse_structured('{"answer": "hi"}', Answer)  # missing required "supported"


def test_generate_structured_retries_with_the_error_message():
    prompts = []
    replies = iter(["not json at all", '```json\n{"answer": "ok", "supported": true}\n```'])

    def fake_llm(prompt):
        prompts.append(prompt)
        return next(replies)

    result = generate_structured(fake_llm, "Question?", Answer)
    assert result.answer == "ok" and result.supported is True
    assert len(prompts) == 2
    assert "previous reply was invalid" in prompts[1]
    assert '"supported":"bool"' in prompts[0]  # a compact JSON shape is included in the prompt
    assert '"properties"' not in prompts[0]  # but not the long JSON Schema (saves tokens)


def test_generate_structured_gives_up_after_the_retries():
    calls = []

    def always_bad(prompt):
        calls.append(prompt)
        return "nope"

    with pytest.raises(RuntimeError):
        generate_structured(always_bad, "Q", Summary, retries=1)
    assert len(calls) == 2