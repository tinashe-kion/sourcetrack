"""SourceTrack MCP server skeleton.

Run over stdio (default):   python server.py
Run over SSE (HTTP):        python server.py --transport sse --port 8000
"""
import json 
import argparse
import os

import psycopg
from psycopg.rows import dict_row
from mcp.server.fastmcp import FastMCP

# Same database as the Docker container (host port 5433)
DATABASE_URL = os.environ.get(
    "DATABASE_URL", "postgresql://app:app@localhost:5433/docint"
)

mcp = FastMCP("sourcetrack")


@mcp.tool()
def list_sources() -> list[dict]:
    """List every uploaded document (source) in the library."""
    with psycopg.connect(DATABASE_URL, row_factory=dict_row) as conn:
        rows = conn.execute(
            """
            SELECT id, filename, file_type, size_bytes, tags, uploaded_at
            FROM documents
            ORDER BY uploaded_at DESC
            """
        ).fetchall()

    # Convert UUIDs and timestamps to plain strings so they send cleanly as JSON
    return [
        {
            "id": str(r["id"]),
            "filename": r["filename"],
            "file_type": r["file_type"],
            "size_bytes": r["size_bytes"],
            "tags": r["tags"],
            "uploaded_at": r["uploaded_at"].isoformat(),
        }
        for r in rows
    ]



EMBEDDING_DIMS = 384


def _citation(row: dict) -> dict:
    """Citation metadata the frontend uses to highlight the source."""
    return {
        "chunk_id": str(row["chunk_id"]),
        "document_id": str(row["document_id"]),
        "filename": row["filename"],
        "page_number": row["page_number"],
        "char_start": row["char_start"],
        "char_end": row["char_end"],
    }


@mcp.tool()
def search_citations(
    query: str,
    limit: int = 5,
    query_embedding: list[float] | None = None,
) -> list[dict]:
    """Search the library and return exact source chunks with citation metadata.

    Uses hybrid search (meaning + keywords) when query_embedding (384 numbers)
    is given, otherwise keyword-only search.
    """
    limit = max(1, min(limit, 20))

    if query_embedding is not None:
        if len(query_embedding) != EMBEDDING_DIMS:
            raise ValueError(f"query_embedding must have {EMBEDDING_DIMS} numbers")
        vec = "[" + ",".join(str(x) for x in query_embedding) + "]"
        sql = """
            SELECT h.chunk_id, h.document_id, d.filename, h.page_number,
                   h.char_start, h.char_end, h.content, h.score
            FROM hybrid_search(%s, %s::vector, %s) h
            JOIN documents d ON d.id = h.document_id
            ORDER BY h.score DESC
        """
        params = (query, vec, limit)
    else:
        sql = """
            SELECT c.id AS chunk_id, c.document_id, d.filename, c.page_number,
                   c.char_start, c.char_end, c.content,
                   ts_rank_cd(c.tsv, q)::float8 AS score
            FROM chunks c
            JOIN documents d ON d.id = c.document_id,
                 websearch_to_tsquery('english', %s) q
            WHERE c.tsv @@ q
            ORDER BY score DESC
            LIMIT %s
        """
        params = (query, limit)

    with psycopg.connect(DATABASE_URL, row_factory=dict_row) as conn:
        rows = conn.execute(sql, params).fetchall()

    return [
        {"text": r["content"], "score": r["score"], "citation": _citation(r)}
        for r in rows
    ]


@mcp.tool()
def fetch_passage(chunk_id: str) -> dict:
    """Fetch one exact source chunk by its ID, with citation metadata."""
    with psycopg.connect(DATABASE_URL, row_factory=dict_row) as conn:
        row = conn.execute(
            """
            SELECT c.id AS chunk_id, c.document_id, d.filename, c.page_number,
                   c.char_start, c.char_end, c.content
            FROM chunks c
            JOIN documents d ON d.id = c.document_id
            WHERE c.id = %s::uuid
            """,
            (chunk_id,),
        ).fetchone()

    if row is None:
        raise ValueError(f"No chunk found with id {chunk_id}")
    return {"text": row["content"], "citation": _citation(row)}


@mcp.resource("sources://documents")
def documents_resource() -> str:
    """Metadata for every document in the library (JSON)."""
    return json.dumps(list_sources(), indent=2)


@mcp.resource("sources://documents/{document_id}")
def document_resource(document_id: str) -> str:
    """Metadata for one document, including how many chunks it has (JSON)."""
    with psycopg.connect(DATABASE_URL, row_factory=dict_row) as conn:
        row = conn.execute(
            """
            SELECT d.id, d.filename, d.file_type, d.size_bytes, d.tags,
                   d.uploaded_at,
                   (SELECT count(*) FROM chunks c WHERE c.document_id = d.id)
                       AS chunk_count
            FROM documents d
            WHERE d.id = %s::uuid
            """,
            (document_id,),
        ).fetchone()

    if row is None:
        raise ValueError(f"No document found with id {document_id}")
    return json.dumps(
        {
            "id": str(row["id"]),
            "filename": row["filename"],
            "file_type": row["file_type"],
            "size_bytes": row["size_bytes"],
            "tags": row["tags"],
            "uploaded_at": row["uploaded_at"].isoformat(),
            "chunk_count": row["chunk_count"],
        },
        indent=2,
    )


@mcp.prompt()
def answer_with_citations(question: str) -> str:
    """Prompt template: answer a question using only cited source passages."""
    return (
        f"Question: {question}\n\n"
        "Use the search_citations tool to find source passages. Answer using "
        "ONLY those passages. After each claim, cite it as "
        "[filename, page, characters start-end] from the citation metadata. "
        "If the passages do not support an answer, say so and do not guess."
    )



if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--transport", choices=["stdio", "sse"], default="stdio")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()

    if args.transport == "sse":
        mcp.settings.host = args.host
        mcp.settings.port = args.port
    mcp.run(transport=args.transport)

#this is a simple server that implements the MCP 
# interface for SourceTrack. It provides tools to list sources, 
# search citations, and fetch passages, as well as 
# resources for documents and a prompt template for answering questions with citations. 
# The server can run over stdio or SSE (HTTP) transport.
# how this works: the server connects to a PostgreSQL database, 
# retrieves documents and chunks, and exposes them through the MCP interface. 
# The tools allow clients to interact with the data, 
# while the resources provide structured access to document metadata. 
# The prompt template guides users in generating answers based on cited sources.