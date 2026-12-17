"""SourceTrack MCP server (feature 8 and the MCP exam topic).

It reads the SAME database as the FastAPI backend, by reusing the backend's code.

Tools:
  list_sources        every uploaded document
  search_documents    find passages in the uploaded documents, ready to cite
  fetch_passage       one exact passage by its chunk id
  search_references   approved outside sources (Wikipedia) for gaps in the documents

Run over stdio (default, used by the Claude agent):  python server.py
Run over SSE (HTTP, used by main.py):                python server.py --transport sse --port 8765
"""
import argparse
import sys
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")
sys.path.insert(0, str(ROOT / "backend"))

from mcp.server.fastmcp import FastMCP  # noqa: E402
from sqlalchemy import select  # noqa: E402

from app import references  # noqa: E402
from app.database import SessionLocal  # noqa: E402
from app.models import Chunk, Document, User  # noqa: E402
from app.retrieval import retrieve  # noqa: E402

mcp = FastMCP("sourcetrack")


def _user_id(db, email: str) -> int:
    """MCP has no login screen, so tools say whose library to use by email."""
    user = db.scalar(select(User).where(User.email == email.strip().lower()))
    if user is None:
        raise ValueError(f"No SourceTrack user with email {email}")
    return user.id


@mcp.tool()
def list_sources(email: str) -> list[dict]:
    """List every document (source) in this user's SourceTrack library."""
    with SessionLocal() as db:
        docs = db.scalars(
            select(Document)
            .where(Document.owner_id == _user_id(db, email))
            .order_by(Document.uploaded_at.desc())
        ).all()
        return [
            {
                "id": d.id,
                "title": d.title,
                "source_type": d.source_type,
                "page_count": d.page_count,
                "tags": d.tags,
                "uploaded_at": d.uploaded_at.isoformat(),
            }
            for d in docs
        ]


@mcp.tool()
def search_documents(email: str, query: str, limit: int = 5) -> dict:
    """Search the user's uploaded documents. Returns passages with citation details
    (doc_id, chunk_id, page, start_offset, end_offset) so answers can cite them."""
    with SessionLocal() as db:
        chunks = retrieve(db, _user_id(db, email), query, None, max(1, min(limit, 20)))
    return {"results": [c.model_dump() for c in chunks]}


@mcp.tool()
def fetch_passage(email: str, chunk_id: int) -> dict:
    """Fetch one exact passage by its chunk id, with its document title and page."""
    with SessionLocal() as db:
        chunk = db.get(Chunk, chunk_id)
        if chunk is None or chunk.document.owner_id != _user_id(db, email):
            raise ValueError(f"No passage with id {chunk_id}")
        return {
            "doc_id": chunk.document_id,
            "chunk_id": chunk.id,
            "title": chunk.document.title,
            "page": chunk.page,
            "start_offset": chunk.start_offset,
            "end_offset": chunk.end_offset,
            "text": chunk.text,
        }


@mcp.tool()
def search_references(query: str, limit: int = 3) -> dict:
    """Search APPROVED outside sources (Wikipedia only) for background the uploaded documents
    do not cover. Results are background, never evidence from the user's own sources."""
    return {
        "approved_sources": list(references.APPROVED_SOURCES),
        "results": references.search_references(query, limit),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--transport", choices=["stdio", "sse"], default="stdio")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()

    if args.transport == "sse":
        mcp.settings.host = args.host
        mcp.settings.port = args.port
    mcp.run(transport=args.transport)
