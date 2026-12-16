import asyncio
import os
import sys

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

DATABASE_URL = os.environ.get(
    "DATABASE_URL", "postgresql://app:app@localhost:5433/docint"
)


async def main():
    params = StdioServerParameters(
        command=sys.executable,
        args=["server.py"],
        env={"DATABASE_URL": DATABASE_URL},  # pass the database address to the server
    )
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            tools = await session.list_tools()
            print("Tools:", [t.name for t in tools.tools])
            result = await session.call_tool("list_sources", {})
            print("Result:", result.content)


asyncio.run(main())