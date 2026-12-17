"""Configuration for the SourceTrack research agent (Claude Agent SDK exam exercise).

The agent is built with the Claude Agent SDK, but it runs on DeepSeek, like the rest of
SourceTrack. DeepSeek offers an Anthropic-compatible API, so we point the SDK at
https://api.deepseek.com/anthropic and use the same DEEPSEEK_API_KEY as the web app.

What this shows:
- MCP:         the agent gets its tools from our own MCP server (mcp-server/server.py)
- Hooks:       PreToolUse cleans the search query, PostToolUse formats results for citing
- Subagents:   summarizer, comparer and verifier, each with its own small job and tools
- Skills:      loaded from .claude/skills (links to the /skills folder)
- Structured:  the final answer must match the AgentReport JSON schema
"""

import os
import sys
from pathlib import Path

from claude_agent_sdk import AgentDefinition, ClaudeAgentOptions, HookMatcher
from dotenv import load_dotenv
from pydantic import BaseModel

# Project directories
PROJECT_ROOT = Path(__file__).resolve().parent.parent
BACKEND_ROOT = PROJECT_ROOT / "backend"
MCP_SERVER = PROJECT_ROOT / "mcp-server" / "server.py"

# Load environment variables from the project root.
load_dotenv(PROJECT_ROOT / ".env")

# Allow the agent to import the existing backend hooks.
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.agent_hooks import pre_search_hook, post_search_hook  # noqa: E402

DEEPSEEK_ANTHROPIC_URL = "https://api.deepseek.com/anthropic"
DEEPSEEK_MODEL = os.getenv("DEEPSEEK_MODEL", "deepseek-flash")


def deepseek_env() -> dict:
    """Environment that makes the Agent SDK talk to DeepSeek instead of Anthropic."""
    key = os.getenv("DEEPSEEK_API_KEY", "")
    return {
        "ANTHROPIC_BASE_URL": DEEPSEEK_ANTHROPIC_URL,
        "ANTHROPIC_AUTH_TOKEN": key,
        "ANTHROPIC_API_KEY": key,
        "ANTHROPIC_MODEL": DEEPSEEK_MODEL,
        # Background and subagent calls go to DeepSeek too.
        "ANTHROPIC_DEFAULT_OPUS_MODEL": DEEPSEEK_MODEL,
        "ANTHROPIC_DEFAULT_SONNET_MODEL": DEEPSEEK_MODEL,
        "ANTHROPIC_DEFAULT_HAIKU_MODEL": DEEPSEEK_MODEL,
        "CLAUDE_CODE_SUBAGENT_MODEL": DEEPSEEK_MODEL,
    }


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

How to work:
- Use search_documents and fetch_passage for evidence. Every fact needs a citation.
- Only if the documents leave a gap, use search_references for outside background and label it.
- Hand work to your subagents: summarizer for long documents, comparer when sources disagree,
  verifier to check every quote before you give the final answer.
- Put your own judgement in "opinions", never in "facts".
"""

TOOL = "mcp__sourcetrack__"
READ_TOOLS = [TOOL + "list_sources", TOOL + "search_documents", TOOL + "fetch_passage"]


class AgentCitation(BaseModel):
    marker: int
    doc_id: int
    chunk_id: int
    quote: str


class AgentReport(BaseModel):
    """Structured output: the shape of the agent's final answer."""

    answer: str
    facts: list[str]
    opinions: list[str]
    citations: list[AgentCitation]
    outside_background: list[str] = []
    supported: bool


SUBAGENTS = {
    "summarizer": AgentDefinition(
        description="Summarizes one long document into key findings with exact quotes.",
        prompt="Follow the summarization skill. Use fetch_passage and search_documents. "
        "Return at most 7 findings, each with chunk_id and an exact quote.",
        tools=READ_TOOLS,
        model="inherit",
    ),
    "comparer": AgentDefinition(
        description="Compares several documents and lists agreements and contradictions.",
        prompt="Follow the source-comparison skill. Never blend sources into one view. "
        "Give agreements, contradictions and method differences, each with quotes from both sides.",
        tools=READ_TOOLS,
        model="inherit",
    ),
    "verifier": AgentDefinition(
        description="Checks that every quote really appears in the passage it cites.",
        prompt="For each citation call fetch_passage and check the quote is word for word in "
        "the text. Report which citations pass and which fail. Do not add new facts.",
        tools=[TOOL + "fetch_passage"],
        model="inherit",
    ),
}


def create_agent_options(email: str = "demo@sourcetrack.app") -> ClaudeAgentOptions:
    """Build Claude Agent SDK options with SourceTrack search hooks."""

    return ClaudeAgentOptions(
        system_prompt=SYSTEM_PROMPT + f"\nThe user's SourceTrack email is {email}. "
        "Pass it as the email argument to every sourcetrack tool.",
        mcp_servers={
            "sourcetrack": {
                "type": "stdio",
                "command": sys.executable,
                "args": [str(MCP_SERVER)],
            }
        },
        allowed_tools=READ_TOOLS + [TOOL + "search_references", "Task", "Agent", "Skill"],
        # Token saving: only load the built-in tools the agent needs (subagents and skills),
        # so DeepSeek is not sent the definitions of Bash, Edit, WebSearch and the rest.
        tools=["Task", "Agent", "Skill"],
        agents=SUBAGENTS,
        setting_sources=["project"],
        cwd=str(PROJECT_ROOT),
        model=DEEPSEEK_MODEL,
        env=deepseek_env(),
        output_format={"type": "json_schema", "schema": AgentReport.model_json_schema()},
        hooks={
            "PreToolUse": [
                HookMatcher(
                    matcher=r".*search_documents",
                    hooks=[pre_search_hook],
                )
            ],
            "PostToolUse": [
                HookMatcher(
                    matcher=r".*search_documents",
                    hooks=[post_search_hook],
                )
            ],
        },
        max_turns=8,  # token saving: stop long tool loops early
    )
