"""Claude Agent SDK runner for SourceTrack.

It runs on DeepSeek (see agent/config.py). Try it with DEEPSEEK_API_KEY in .env and the
app's database running:
    .venv/bin/python -m agent.runner "Do night shifts raise nurse error rates?"
"""

import asyncio
import json
import sys

from claude_agent_sdk import (
    AssistantMessage,
    ClaudeSDKClient,
    ResultMessage,
)

from agent.config import create_agent_options


async def ask_agent(question: str, email: str = "demo@sourcetrack.app") -> str:
    """Send a question to the agent (running on DeepSeek) and return its final response."""

    if not question or not question.strip():
        raise ValueError("Question cannot be empty.")

    options = create_agent_options(email)
    response_parts = []

    async with ClaudeSDKClient(options=options) as client:
        await client.query(question)

        async for message in client.receive_response():
            if isinstance(message, AssistantMessage):
                for block in message.content:
                    if hasattr(block, "text"):
                        response_parts.append(block.text)

            if isinstance(message, ResultMessage):
                # With output_format set, the checked JSON answer arrives here.
                if message.structured_output is not None:
                    return json.dumps(message.structured_output, indent=2)
                break

    return "\n".join(response_parts).strip()


if __name__ == "__main__":
    asked = " ".join(sys.argv[1:]) or "What do my sources say, and where do they disagree?"
    print(asyncio.run(ask_agent(asked)))
