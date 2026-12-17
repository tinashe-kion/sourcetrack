"""Checks for the DeepSeek token-saving measures."""
from types import SimpleNamespace

from app.ai import client
from app.ai.research import sources_block
from app.ai_schemas import RetrievedChunk


def chunk(chunk_id, start, text):
    return RetrievedChunk(chunk_id=chunk_id, doc_id=1, title="t", page=None, start_offset=start,
                          end_offset=start + len(text), text=text, score=1.0)


def test_overlapping_text_is_sent_once():
    block = sources_block([chunk(1, 0, "aaaa bbbb"), chunk(2, 5, "bbbb cccc")])
    assert block.count("bbbb") == 1 and "cccc" in block


def test_same_call_is_answered_from_the_cache(monkeypatch):
    calls = []

    def create(**kwargs):
        calls.append(kwargs)
        usage = SimpleNamespace(prompt_tokens=10, completion_tokens=5, prompt_cache_hit_tokens=0)
        message = SimpleNamespace(content="hello")
        return SimpleNamespace(choices=[SimpleNamespace(message=message)], usage=usage)

    fake = SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=create)))
    monkeypatch.setattr(client, "get_client", lambda: fake)
    monkeypatch.setattr(client, "_cache", {})
    messages = [{"role": "user", "content": "same question"}]
    assert client.chat(messages) == "hello"
    assert client.chat(messages) == "hello"
    assert len(calls) == 1
