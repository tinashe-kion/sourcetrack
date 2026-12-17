import asyncio
import json
import os
import sys

import psycopg
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from pydantic import AnyUrl

DATABASE_URL = os.environ.get(
    "DATABASE_URL", "postgresql://app:app@localhost:5433/docint"
)
FILENAME = "itest-demo.txt"
TEXT = "Revenue grew 12 percent in 2025."
failures = []


def check(name, condition):
    print(("PASS" if condition else "FAIL"), "-", name)
    if not condition:
        failures.append(name)


def seed():
    with psycopg.connect(DATABASE_URL) as conn:
        conn.execute("DELETE FROM documents WHERE filename = %s", (FILENAME,))
        doc_id = conn.execute(
            "INSERT INTO documents (filename, file_type, size_bytes) "
            "VALUES (%s, 'txt', 100) RETURNING id",
            (FILENAME,),
        ).fetchone()[0]
        conn.execute(
            "INSERT INTO chunks (document_id, chunk_index, page_number, "
            "char_start, char_end, content) VALUES (%s, 0, 1, 0, 32, %s)",
            (doc_id, TEXT),
        )
    return str(doc_id)


def cleanup():
    with psycopg.connect(DATABASE_URL) as conn:
        conn.execute("DELETE FROM documents WHERE filename = %s", (FILENAME,))


async def run(doc_id):
    params = StdioServerParameters(
        command=sys.executable,
        args=["server.py"],
        env={"DATABASE_URL": DATABASE_URL},
    )
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()

            # Tools
            tools = {t.name for t in (await session.list_tools()).tools}
            check("tools registered", {"list_sources", "search_citations", "fetch_passage"} <= tools)

            found = await session.call_tool("search_citations", {"query": "revenue"})
            hits = [json.loads(c.text) for c in found.content]
            mine = [h for h in hits if h["citation"]["document_id"] == doc_id]
            check("search_citations returns the chunk", len(mine) == 1 and mine[0]["text"] == TEXT)
            citation = mine[0]["citation"] if mine else {}
            check("citation has filename, page and char range",
                  citation.get("filename") == FILENAME
                  and citation.get("page_number") == 1
                  and citation.get("char_start") == 0
                  and citation.get("char_end") == 32)

            passage = await session.call_tool(
                "fetch_passage", {"chunk_id": citation.get("chunk_id", "")}
            )
            check("fetch_passage returns exact text",
                  json.loads(passage.content[0].text)["text"] == TEXT)

            # Resources
            res = await session.list_resources()
            check("documents resource listed",
                  any(str(r.uri) == "sources://documents" for r in res.resources))
            tmpl = await session.list_resource_templates()
            check("document template listed",
                  any("{document_id}" in str(t.uriTemplate) for t in tmpl.resourceTemplates))

            all_docs = await session.read_resource(AnyUrl("sources://documents"))
            check("documents resource contains the demo document",
                  FILENAME in all_docs.contents[0].text)

            one = await session.read_resource(AnyUrl(f"sources://documents/{doc_id}"))
            meta = json.loads(one.contents[0].text)
            check("document resource shows filename and chunk_count",
                  meta["filename"] == FILENAME and meta["chunk_count"] == 1)

            # Prompt
            prompts = {p.name for p in (await session.list_prompts()).prompts}
            check("prompt registered", "answer_with_citations" in prompts)
            prompt = await session.get_prompt("answer_with_citations", {"question": "How much did revenue grow?"})
            check("prompt includes the question",
                  "How much did revenue grow?" in prompt.messages[0].content.text)


doc_id = seed()
try:
    asyncio.run(run(doc_id))
finally:
    cleanup()

print()
print("ALL CHECKS PASSED" if not failures else f"{len(failures)} CHECK(S) FAILED")
sys.exit(1 if failures else 0)

#this is a simple integration test that runs 
#the server over stdio and checks that the 
#tools, resources, and prompt are working as expected. 
#It seeds a document and chunk into the database, 
#runs the tests, and cleans up afterward.