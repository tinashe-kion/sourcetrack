"""Quick check that the MCP server works.   Run:  python test_client.py you@example.com"""
import asyncio
import json
import sys

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def main(email: str):
    params = StdioServerParameters(command=sys.executable, args=["server.py"])
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            tools = await session.list_tools()
            print("Tools:", [t.name for t in tools.tools])

            sources = await session.call_tool("list_sources", {"email": email})
            print("Sources:", sources.content[0].text[:300] if sources.content else "none")

            found = await session.call_tool("search_documents", {"email": email, "query": "study"})
            results = json.loads(found.content[0].text)["results"]
            print("Search found", len(results), "passages")

            if results:
                passage = await session.call_tool(
                    "fetch_passage", {"email": email, "chunk_id": results[0]["chunk_id"]}
                )
                print("Passage:", passage.content[0].text[:200])

            refs = await session.call_tool("search_references", {"query": "shift work"})
            print("References:", refs.content[0].text[:200])


asyncio.run(main(sys.argv[1] if len(sys.argv) > 1 else "demo@sourcetrack.app"))
