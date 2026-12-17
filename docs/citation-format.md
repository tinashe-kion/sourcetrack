# SourceTrack Citation Format & Document Schema

This document defines the JSON shapes shared by `/frontend`, `/backend`, `/backend/db`, `/mcp-server`, `/ai` and `/agent`. The source of truth in code is `backend/app/ai_schemas.py` and `backend/app/schemas.py`. The endpoints are listed in `docs/api-contract.md`.

---

## 1. Document

A document is a file or pasted text that has been uploaded and processed.

```json
{
  "id": 16,
  "title": "lesotho-notes.txt",
  "source_type": "txt",
  "size_bytes": 190,
  "page_count": null,
  "chunk_count": 1,
  "tags": ["geo", "week1"],
  "status": "ready",
  "uploaded_at": "2026-12-14T17:18:30.476103Z"
}
```

- `id` is a number.
- `source_type` is `pdf`, `docx`, `txt` or `md`.
- `status` is `ready`, `processing` or `error`.
- `GET /documents/{id}` also returns `full_text`, the whole text of the document.

## 2. Chunk

A document is cut into chunks of up to 1500 characters with a 200-character overlap. A chunk never crosses a page.

```json
{
  "id": 30,
  "document_id": 16,
  "chunk_index": 0,
  "page": null,
  "start_offset": 0,
  "end_offset": 190,
  "text": "SourceTrack helps research teams. ..."
}
```

- `page` starts at 1 for PDFs. It is `null` for DOCX, TXT and MD.
- Guarantee: `full_text.slice(start_offset, end_offset) === text`.

## 3. Citation

```json
{
  "marker": 1,
  "doc_id": 16,
  "chunk_id": 30,
  "page": null,
  "start_offset": 0,
  "end_offset": 190,
  "quote": "The capital of Lesotho is Maseru. ..."
}
```

- `marker` is the number used inline in the answer, for example `[1]`. Markers are 1-based.
- `start_offset` and `end_offset` point into the document's `full_text`.
- `quote` is the cited passage.

## 4. Answer (response of `POST /query`)

```json
{
  "answer": "The capital is Maseru [1].",
  "citations": [
    {
      "marker": 1,
      "doc_id": 16,
      "chunk_id": 30,
      "page": null,
      "start_offset": 0,
      "end_offset": 190,
      "quote": "The capital of Lesotho is Maseru. ..."
    }
  ],
  "supported": true,
  "refusal_reason": null
}
```

When the documents do not support an answer: `"supported": false`, `"citations": []` and a `refusal_reason` such as `"no_relevant_sources"`.

## 5. Showing a citation in the viewer

1. `GET /documents/{doc_id}` and read `full_text`.
2. Highlight `full_text.slice(start_offset, end_offset)`.
3. Show `page` if it is not `null`.
