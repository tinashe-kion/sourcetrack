"""Claude Agent SDK hooks (plain async functions - this file does not import the SDK).

PreToolUse  -> runs BEFORE a tool: validate / clean the search query, or deny the call.
PostToolUse -> runs AFTER a tool: format the results so the model can cite them.


*****Person 5 wires them into the agent like this:

    from claude_agent_sdk import ClaudeAgentOptions, HookMatcher
    from app.agent_hooks import pre_search_hook, post_search_hook

    options = ClaudeAgentOptions(
        hooks={
            "PreToolUse":  [HookMatcher(matcher=".*search_documents", hooks=[pre_search_hook])],
            "PostToolUse": [HookMatcher(matcher=".*search_documents", hooks=[post_search_hook])],
        },
    )
"""
import asyncio
import json
from typing import Any

from .validation import ValidationFailure, clean_query, format_search_results


async def pre_search_hook(input_data: dict[str, Any], tool_use_id: str | None, context: Any) -> dict[str, Any]:
    tool_input = input_data.get("tool_input") or {}
    try:
        cleaned = clean_query(str(tool_input.get("query", "")))
    except ValidationFailure as e:
        return {
            "hookSpecificOutput": {
                "hookEventName": "PreToolUse",
                "permissionDecision": "deny",
                "permissionDecisionReason": f"Invalid search query: {e}",
            }
        }
    return {
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "allow",
            "updatedInput": {**tool_input, "query": cleaned},
        }
    }


def _parse_results(resp: Any) -> list[dict]:
    if isinstance(resp, str):
        try:
            resp = json.loads(resp)
        except ValueError:
            return []
    if isinstance(resp, dict) and "content" in resp:  # MCP-style response
        resp = resp["content"]
    if isinstance(resp, list) and resp and all(isinstance(b, dict) and b.get("type") == "text" for b in resp):
        try:
            resp = json.loads(resp[0]["text"])
        except (ValueError, KeyError):
            return []
    if isinstance(resp, dict) and "results" in resp:
        resp = resp["results"]
    if isinstance(resp, list) and all(isinstance(r, dict) for r in resp):
        return resp
    return []


async def post_search_hook(input_data: dict[str, Any], tool_use_id: str | None, context: Any) -> dict[str, Any]:
    results = _parse_results(input_data.get("tool_response"))
    if not results:
        return {}
    return {
        "hookSpecificOutput": {
            "hookEventName": "PostToolUse",
            "additionalContext": "Search results (cite with the [n] markers):\n" + format_search_results(results),
        }
    }


if __name__ == "__main__":  # quick manual demo:  python -m app.agent_hooks
    print(asyncio.run(pre_search_hook({"tool_input": {"query": "  what   is\x00 RAG? "}}, None, None)))
    print(asyncio.run(pre_search_hook({"tool_input": {"query": "   "}}, None, None)))
    fake = {"tool_response": json.dumps({"results": [
        {"doc_id": 1, "chunk_id": 7, "page": 2, "start_offset": 10, "end_offset": 90,
         "text": "RAG combines retrieval and generation."}
    ]})}
    print(asyncio.run(post_search_hook(fake, None, None)))