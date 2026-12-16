"""Configuration for the SourceTrack Claude Agent"""

import sys
from pathlib import Path

from claude_agent_sdk import ClaudeAgentOptions, HookMatcher
from dotenv import load_dotenv

# Project directories
PROJECT_ROOT = Path(__file__).resolve().parent.parent
BACKEND_ROOT = PROJECT_ROOT / "backend"

# Load environment variables from the project root.
load_dotenv(PROJECT_ROOT / ".env")

# Allow the agent to import the existing backend hooks.
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.agent_hooks import pre_search_hook, post_search_hook  # noqa: E402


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


def create_agent_options() -> ClaudeAgentOptions:
    """Build Claude Agent SDK options with SourceTrack search hooks."""

    return ClaudeAgentOptions(
        system_prompt=SYSTEM_PROMPT,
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
        max_turns=5,
    )
