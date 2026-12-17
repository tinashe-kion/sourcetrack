"""SourceTrack MCP server skeleton.

Run over stdio (default):   python server.py
Run over SSE (HTTP):        python server.py --transport sse --port 8000
"""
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

