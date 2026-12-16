# SourceTrack Citation Format & Source Schema

This document defines the canonical JSON structures shared across `/frontend`, `/backend`, `/backend/db`, `/mcp-server`, and `/ai`. All services must adhere to these field names, types, and formatting rules.

---

## 1. Source Document Schema (`SourceDocument`)

Represents an ingested document, note, or URL stored in PostgreSQL and returned by `GET /sources`, `POST /sources/upload`, and `POST /sources`.

### JSON Example

```json
{
  "id": "src_001",
  "title": "lecture-04-mcp-architecture.pdf",
  "source_type": "pdf",
  "chunk_count": 14,
  "status": "ready",
  "uploaded_at": "2026-12-15T10:15:30Z",
  "metadata": {
    "file_size_bytes": 248320,
    "page_count": 6,
    "duration_seconds": null,
    "origin_url": null
  }
}
{
  "chunk_id": "chk_001_07",
  "source_id": "src_001",
  "chunk_index": 7,
  "content": "In modern agentic architectures, tight coupling between prompts and external APIs creates brittle pipelines. MCP separates tool execution from model reasoning by exposing structured tools and read-only resources over JSON-RPC.",
  "offsets": {
    "page": 4,
    "section": "Section 2.1",
    "timestamp_start": null,
    "timestamp_end": null,
    "char_start": 4120,
    "char_end": 4345
  }
}

{
  "answer": "Based on your uploaded sources, the Model Context Protocol (MCP) separates tool execution from model reasoning by exposing structured tools and read-only resources over JSON-RPC [1].",
  "citations": [
    {
      "id": "cit_1",
      "index": 1,
      "source_id": "src_001",
      "source_title": "lecture-04-mcp-architecture.pdf",
      "location": "Page 4 • Chunk #7",
      "snippet": "MCP separates tool execution from model reasoning by exposing structured tools and read-only resources over JSON-RPC.",
      "full_context": "In modern agentic architectures, tight coupling between prompts and external APIs creates brittle pipelines. MCP separates tool execution from model reasoning by exposing structured tools and read-only resources over JSON-RPC. This allows any compliant client to inspect schemas dynamically without hardcoding endpoints.",
      "offsets": {
        "page": 4,
        "timestamp_start": null,
        "timestamp_end": null,
        "char_start": 4231,
        "char_end": 4345
      }
    }
  ]
}
```
