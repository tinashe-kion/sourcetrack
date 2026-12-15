import asyncio
import json

from app.agent_hooks import post_search_hook, pre_search_hook

RESULT = {"doc_id": 1, "chunk_id": 2, "page": 3, "start_offset": 0, "end_offset": 5, "text": "hello"}


def run(coro):
    return asyncio.run(coro)


def test_pre_hook_cleans_the_query_and_keeps_other_arguments():
    out = run(pre_search_hook({"tool_input": {"query": " hi   there ", "k": 3}}, None, None))
    decision = out["hookSpecificOutput"]
    assert decision["permissionDecision"] == "allow"
    assert decision["updatedInput"] == {"query": "hi there", "k": 3}


def test_pre_hook_denies_empty_queries_with_a_reason():
    for tool_input in ({"query": "  "}, {}, {"query": "\x00"}):
        out = run(pre_search_hook({"tool_input": tool_input}, None, None))
        decision = out["hookSpecificOutput"]
        assert decision["permissionDecision"] == "deny"
        assert "empty" in decision["permissionDecisionReason"]


def test_post_hook_formats_plain_json_results():
    out = run(post_search_hook({"tool_response": json.dumps([RESULT])}, None, None))
    assert "[1] (doc 1, chunk 2, p.3" in out["hookSpecificOutput"]["additionalContext"]


def test_post_hook_formats_mcp_style_results():
    mcp = {"content": [{"type": "text", "text": json.dumps({"results": [RESULT]})}]}
    out = run(post_search_hook({"tool_response": mcp}, None, None))
    assert "doc 1, chunk 2" in out["hookSpecificOutput"]["additionalContext"]


def test_post_hook_ignores_responses_it_cannot_parse():
    assert run(post_search_hook({"tool_response": "not json"}, None, None)) == {}
    assert run(post_search_hook({}, None, None)) == {}