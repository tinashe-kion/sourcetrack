import asyncio
import json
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
        env={"DATABASE_URL": DATABASE_URL},
    )
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            tools = await session.list_tools()
            print("Tools:", [t.name for t in tools.tools])

            found = await session.call_tool("search_citations", {"query": "revenue"})
            print("Search:", found.content)

            first = json.loads(found.content[0].text)
            chunk_id = first["citation"]["chunk_id"]
            passage = await session.call_tool("fetch_passage", {"chunk_id": chunk_id})
            print("Passage:", passage.content)


asyncio.run(main())