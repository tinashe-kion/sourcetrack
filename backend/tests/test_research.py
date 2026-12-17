"""Tests for the 10 research features. DeepSeek is replaced by a fake that quotes the chunks."""
import json
import re
from types import SimpleNamespace

import pytest

from tests.helpers import register

DOC_A = (
    "A 2019 survey of 120 nurses in Durban found that night shifts raised error rates by 18 percent. "
    "The authors assume shift length is the main cause."
)
DOC_B = (
    "A 2024 national study of 4,000 nurses found no link between night shifts and error rates. "
    "It was funded by a hospital group."
)


def chunks_in(prompt):
    return re.findall(r'<chunk chunk_id="(\d+)"[^>]*>\n(.*?)\n</chunk>', prompt, re.DOTALL)


def fake_model(prompt):
    found = chunks_in(prompt)
    ev = [{"chunk_id": int(cid), "quote": text[:40]} for cid, text in found]
    fact = {"statement": "Night shifts and errors", "evidence": ev[:1]}
    both = {"statement": "The studies disagree", "evidence": ev[:2]}
    fake_fact = {"statement": "Made up", "evidence": [{"chunk_id": ev[0]["chunk_id"], "quote": "not in text"}]}
    if "keys verdict, facts, critiques" in prompt:
        out = {"verdict": "weak", "facts": [fact, fake_fact], "overall_opinion": "Thin argument.",
               "critiques": [{"issue_type": "overclaim", "excerpt": "always", "comment": "Too strong.",
                              "severity": "high", "evidence": ev[:1]}]}
    elif "keys agreements" in prompt:
        out = {"agreements": [], "contradictions": [both], "method_differences": [fact],
               "changes_over_time": [], "analyst_note": "Sample sizes differ a lot."}
    elif "keys score, facts" in prompt:
        out = {"score": 4, "facts": [fact], "critiques": ["Be more precise."],
               "next_question": "Why might the two studies disagree?"}
    elif "keys reliability, checks" in prompt:
        out = {"reliability": "low", "overall_opinion": "Small sample.",
               "checks": [{"dimension": "sample", "rating": "concern", "facts": [fact], "assessment": "Only 120."}]}
    elif "keys citations and levels" in prompt:
        out = {"citations": [{"marker": 1, **ev[0]}, {"marker": 2, "chunk_id": 999, "quote": "x"}],
               "levels": [{"level": "executive", "text": "Errors rise [1] maybe [2]."},
                          {"level": "plain", "text": "Like a tired driver [1]."}]}
    elif "key conclusions" in prompt:
        out = {"conclusions": [{"statement": "Night shifts raise errors", "supporting": ev[:1], "conflicting": []},
                               {"statement": "Evidence is mixed", "supporting": ev[:2], "conflicting": ev[1:2]}]}
    elif '{"tasks"' in prompt:
        out = {"tasks": [{"title": "Check the 18 percent figure", "kind": "verify", "evidence": ev[0]},
                         {"title": "Fake", "kind": "read", "evidence": {"chunk_id": 1, "quote": "nope"}}]}
    elif "keys facts, caveats, overturned" in prompt:
        earlier = "<earlier_brief>\n" in prompt
        out = {"facts": [both if earlier else fact], "caveats": ["Small samples"],
               "overturned": ["Night shifts and errors"] if earlier else []}
    else:
        raise AssertionError("unknown task")
    return json.dumps(out)


@pytest.fixture(autouse=True)
def fake_research(monkeypatch):
    monkeypatch.setattr("app.ai.research.call_research_model", fake_model)


def setup_docs(client):
    h = register(client)
    ids = []
    for title, text in (("durban.txt", DOC_A), ("national.txt", DOC_B)):
        r = client.post("/documents/text", json={"title": title, "content": text}, headers=h)
        ids.append(r.json()["id"])
    return h, ids


def test_review_keeps_facts_and_opinions_apart(client):
    h, ids = setup_docs(client)
    r = client.post("/research/review", json={"draft": "Night shifts always cause errors."}, headers=h)
    assert r.status_code == 200, r.text
    body = r.json()
    assert len(body["facts"]) == 1 and body["dropped_facts"] == 1
    assert body["facts"][0]["citations"][0]["quote"] in DOC_A
    assert body["facts"][0]["grounding"] in ("paraphrase", "direct_quote")
    assert body["opinions"][0]["kind"] == "lecturer"
    assert body["critiques"][0]["issue_type"] == "overclaim"


def test_compare_labels_two_documents_as_synthesis(client):
    h, ids = setup_docs(client)
    r = client.post("/research/compare", json={"topic": "night shifts", "document_ids": ids}, headers=h)
    body = r.json()
    assert body["contradictions"][0]["grounding"] == "synthesis"
    assert {c["doc_id"] for c in body["contradictions"][0]["citations"]} == set(ids)


def test_viva_scores_only_after_an_answer(client):
    h, ids = setup_docs(client)
    first = client.post("/research/viva", json={"topic": "night shifts"}, headers=h).json()
    assert first["score"] is None and first["next_question"]
    history = [{"role": "examiner", "text": first["next_question"]}, {"role": "student", "text": "Tiredness."}]
    second = client.post("/research/viva", json={"topic": "night shifts", "history": history}, headers=h).json()
    assert second["score"] == 4 and second["opinions"][0]["kind"] == "examiner"


def test_audit_one_document(client):
    h, ids = setup_docs(client)
    body = client.post("/research/audit", json={"document_id": ids[0]}, headers=h).json()
    assert body["reliability"] == "low" and body["checks"][0]["assessment"]["text"] == "Only 120."
    assert client.post("/research/audit", json={"document_id": 99999}, headers=h).status_code == 404


def test_explain_drops_unchecked_markers(client):
    h, ids = setup_docs(client)
    body = client.post("/research/explain", json={"topic": "errors"}, headers=h).json()
    assert [c["marker"] for c in body["citations"]] == [1]
    assert "[2]" not in body["levels"][0]["text"] and "[1]" in body["levels"][0]["text"]
    assert body["levels"][0]["title"] == "Executive summary"


def test_graph_finds_bottlenecks(client):
    h, ids = setup_docs(client)
    body = client.post("/research/graph", json={"question": "Do night shifts raise errors?"}, headers=h).json()
    first, second = body["conclusions"]
    assert first["bottleneck"] is True and first["strength"] == "weak"
    assert second["strength"] == "contested"
    assert len(body["documents"]) == 2


def test_tasks_are_saved_with_their_citation(client):
    h, ids = setup_docs(client)
    r = client.post("/tasks/extract", json={"document_ids": ids[:1]}, headers=h)
    assert r.status_code == 201
    tasks = r.json()
    assert len(tasks) == 1 and tasks[0]["citation"]["doc_id"] == ids[0]
    tid = tasks[0]["id"]
    assert client.patch(f"/tasks/{tid}", json={"status": "done"}, headers=h).json()["status"] == "done"
    assert client.get("/tasks?status=open", headers=h).json() == []
    assert client.delete(f"/tasks/{tid}", headers=h).status_code == 204


def test_brief_refresh_makes_a_diff(client):
    h, ids = setup_docs(client)
    brief = client.post("/briefs", json={"question": "Do night shifts raise errors?", "document_ids": ids[:1]}, headers=h).json()
    assert brief["versions"][0]["version"] == 1
    brief = client.post(f"/briefs/{brief['id']}/refresh", json={"document_ids": ids}, headers=h).json()
    diff = brief["versions"][1]["diff"]
    assert diff["added_documents"] == [ids[1]]
    assert diff["new_support"] == ["The studies disagree"]
    assert diff["overturned"] == ["Night shifts and errors"]


def test_bridge_uses_tool_calling(client, monkeypatch):
    h, ids = setup_docs(client)
    monkeypatch.setenv("DEEPSEEK_API_KEY", "test-key")
    monkeypatch.setattr("app.references.search_references",
                        lambda q, limit=3: [{"title": "Shift work", "url": "https://en.wikipedia.org/wiki/Shift_work", "extract": "Shift work is..."}])
    replies = iter([
        SimpleNamespace(content="", tool_calls=[SimpleNamespace(id="t1", function=SimpleNamespace(name="search_references", arguments='{"query": "shift work"}'))]),
        SimpleNamespace(content='{"gap": true, "gap_description": "No sleep data", "supplementary_summary": "Shift work affects sleep."}', tool_calls=None),
    ])
    monkeypatch.setattr("app.ai.client.chat_with_tools", lambda messages, tools: next(replies))
    body = client.post("/research/bridge", json={"question": "night shifts error rates nurses"}, headers=h).json()
    assert body["gap"] is True and body["references"][0]["title"] == "Shift work"
    assert body["tool_calls"] == ['search_references("shift work")']
    assert body["supplementary_summary"]["kind"] == "outside_background"


def test_no_sources_gives_a_clear_error(client):
    h = register(client)
    r = client.post("/research/compare", json={"topic": "x"}, headers=h)
    assert r.status_code == 400
