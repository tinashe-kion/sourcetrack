
import pytest

from agent.runner import ask_agent


@pytest.mark.asyncio
async def test_ask_agent_rejects_empty_question():
    with pytest.raises(ValueError, match="Question cannot be empty"):
        await ask_agent("")


@pytest.mark.asyncio
async def test_ask_agent_rejects_whitespace_question():
    with pytest.raises(ValueError, match="Question cannot be empty"):
        await ask_agent("   ")
