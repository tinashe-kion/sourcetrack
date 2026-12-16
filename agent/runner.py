
"""Claude Agent SDK runner for SourceTrack."""

from claude_agent_sdk import (
    AssistantMessage,
    ClaudeSDKClient,
    ResultMessage,
)

from agent.config import create_agent_options


async def ask_agent(question: str) -> str:
    """Send a question to Claude and return its final response."""

    if not question or not question.strip():
        raise ValueError("Question cannot be empty.")

    options = create_agent_options()
    response_parts = []

    async with ClaudeSDKClient(options=options) as client:
        await client.query(question)

        async for message in client.receive_response():
            if isinstance(message, AssistantMessage):
                for block in message.content:
                    if hasattr(block, "text"):
                        response_parts.append(block.text)

            if isinstance(message, ResultMessage):
                break

    return "\n".join(response_parts).strip()
