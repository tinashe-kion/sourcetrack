"""Configuration for the SourceTrack Claude Agent."""

import os
import sys
from pathlib import Path

from claude_agent_sdk import ClaudeAgentOptions, HookMatcher
from dotenv import load_dotenv

# Project directories
PROJECT_ROOT = Path(__file__).resolve().parent.parent
BACKEND_ROOT = PROJECT_ROOT / "backend"
MCP_SERVER = PROJECT_ROOT / "mcp-server" / "server.py"
MCP_PYTHON = PROJECT_ROOT / "mcp-server" / ".venv" / "bin" / "python"

# Load environment variables from the project root.
load_dotenv(PROJECT_ROOT / ".env")

# Allow the agent to import the existing backend hooks.
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.agent_hooks import pre_search_hook, post_search_hook  # noqa: E402
from agent.hooks import adapt_search_results  # noqa: E402


SYSTEM_PROMPT = """
You are SourceTrack, an evidence-based document research assistant.

Your responsibilities:
1. Answer questions using the user's uploaded documents.
2. Search for relevant document evidence before answering.
3. Never invent facts, quotes, or citations.
4. Clearly state when the documents do not contain sufficient evidence.
5. Cite search results using their supplied citation markers, such as [1] and [2].
6. Distinguish facts from assumptions.
7. Keep answers clear, accurate, and concise.
"""


async def post_mcp_search_hook(input_data, tool_use_id, context):
    """Adapt MCP citation fields before passing results to the backend hook."""
    adapted_input = dict(input_data)
    adapted_input["tool_response"] = adapt_search_results(
        input_data.get("tool_response")
    )
    return await post_search_hook(adapted_input, tool_use_id, context)


def create_agent_options() -> ClaudeAgentOptions:
    """Build Claude Agent SDK options with SourceTrack MCP and search hooks."""

    database_url = os.environ.get("DATABASE_URL")
    if not database_url:
        raise RuntimeError("DATABASE_URL is missing from the project .env file.")

    if not MCP_PYTHON.exists():
        raise RuntimeError(f"MCP Python environment not found: {MCP_PYTHON}")

    if not MCP_SERVER.exists():
        raise RuntimeError(f"MCP server file not found: {MCP_SERVER}")

    return ClaudeAgentOptions(
        system_prompt=SYSTEM_PROMPT,
        mcp_servers={
            "sourcetrack": {
                "type": "stdio",
                "command": str(MCP_PYTHON),
                "args": [str(MCP_SERVER)],
                "env": {"DATABASE_URL": database_url},
            }
        },
        allowed_tools=[
            "mcp__sourcetrack__list_sources",
            "mcp__sourcetrack__search_citations",
            "mcp__sourcetrack__fetch_passage",
        ],
        hooks={
            "PreToolUse": [
                HookMatcher(
                    matcher=r".*search_citations",
                    hooks=[pre_search_hook],
                )
            ],
            "PostToolUse": [
                HookMatcher(
                    matcher=r".*search_citations",
                    hooks=[post_mcp_search_hook],
                )
            ],
        },
        max_turns=5,
    )
