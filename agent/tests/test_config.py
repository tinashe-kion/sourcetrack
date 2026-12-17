
from claude_agent_sdk import ClaudeAgentOptions

from agent.config import SYSTEM_PROMPT, create_agent_options


def test_create_agent_options_returns_sdk_options():
    options = create_agent_options()

    assert isinstance(options, ClaudeAgentOptions)


def test_agent_has_evidence_based_system_prompt():
    assert "Never invent facts" in SYSTEM_PROMPT
    assert "citation markers" in SYSTEM_PROMPT


def test_agent_registers_search_hooks():
    options = create_agent_options()

    assert "PreToolUse" in options.hooks
    assert "PostToolUse" in options.hooks


def test_agent_runs_on_deepseek(monkeypatch):
    monkeypatch.setenv("DEEPSEEK_API_KEY", "test-key")
    options = create_agent_options()

    assert options.env["ANTHROPIC_BASE_URL"] == "https://api.deepseek.com/anthropic"
    assert options.env["ANTHROPIC_AUTH_TOKEN"] == "test-key"
    assert options.model.startswith("deepseek")
    assert all(agent.model == "inherit" for agent in options.agents.values())
