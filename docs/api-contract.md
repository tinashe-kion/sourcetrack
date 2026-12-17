# SourceTrack REST API contract (Frontend <-> Backend)

- Local base URL: `http://localhost:8000`
- Live, interactive docs: `http://localhost:8000/docs`
- Source of truth for the JSON shapes: `backend/app/schemas.py` and `backend/app/ai_schemas.py`

## Conventions

- JSON everywhere, except file uploads (`multipart/form-data`).
- Everything except `/auth/*` and `/health` needs the header `Authorization: Bearer <access_token>`.
- The API calls them **documents**. The frontend UI calls them **sources**. It is the same thing.
- IDs are integers. Timestamps are ISO 8601 strings; parse them with `new Date(value)`.
- Errors look like `{"detail": "message"}`. For 422 (bad request body) `detail` is a list of problems.

| Status | Meaning                                                                        |
| ------ | ------------------------------------------------------------------------------ |
| 400    | Empty file, empty text, or empty question                                      |
| 401    | Missing, invalid, or expired token                                             |
| 404    | Document or chunk not found (or it belongs to someone else)                    |
| 409    | Email already registered                                                       |
| 413    | File larger than 10 MB                                                         |
| 415    | Unsupported file type (allowed: PDF, DOCX, TXT, MD)                            |
| 422    | Malformed request body, or a file that cannot be read (corrupt or scanned PDF) |
| 502    | The AI could not produce a summary (only `GET /documents/{id}/summary`)        |

## Endpoints

### Auth

`POST /auth/register` and `POST /auth/login`: body `{"email": "a@b.com", "password": "at-least-8-chars"}`

Response `201` (register) / `200` (login): `{"access_token": "...", "token_type": "bearer"}`

### Documents

| Method + path                           | Purpose                                                                                     | Response               |
| --------------------------------------- | ------------------------------------------------------------------------------------------- | ---------------------- |
| `POST /documents`                       | Upload a file. `multipart/form-data` with `file` and optional `tags` (comma-separated text) | `201` Document         |
| `POST /documents/text`                  | Add pasted text. JSON `{"title": "...", "content": "...", "tags": ["a"]}`                   | `201` Document         |
| `GET /documents`                        | List my documents, newest first. Optional `?tag=geo`                                        | `200` list of Document |
| `GET /documents/{id}`                   | One document including `full_text` (used by the citation viewer)                            | `200` DocumentDetail   |
| `GET /documents/{id}/chunks`            | All chunks of a document                                                                    | `200` list of Chunk    |
| `GET /documents/{id}/chunks/{chunk_id}` | One chunk                                                                                   | `200` Chunk            |
| `GET /documents/{id}/summary`           | AI summary with key findings (see Summary below)                                            | `200` Summary          |
| `PUT /documents/{id}/tags`              | Replace tags. JSON `{"tags": ["a", "b"]}`                                                   | `200` Document         |
| `DELETE /documents/{id}`                | Delete a document and its chunks                                                            | `204` (no body)        |

**Document**

```json
{
  "id": 16,
  "title": "notes.txt",
  "source_type": "txt",
  "size_bytes": 191,
  "page_count": 1,
  "chunk_count": 1,
  "tags": ["geo", "week1"],
  "status": "ready",
  "uploaded_at": "2026-12-14T17:18:30.476103Z"
}
```

`source_type` is one of `pdf`, `docx`, `txt`, `md`. `status` is `ready`, `processing` or `error`; today it is always `ready` because files are processed during the upload request. **DocumentDetail** is a Document plus `"full_text": "..."`.

**Chunk**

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

`page` is a 1-based page number for PDFs and `null` for DOCX, TXT and MD (they have no pages).
Guarantee: `document.full_text.slice(start_offset, end_offset) === chunk.text`.
Chunks are up to 1500 characters with a 200-character overlap, and never cross a page.

### Query

`POST /query`: body `{"question": "What is the capital of Lesotho?", "document_ids": [16], "top_k": 5}`
(`document_ids` and `top_k` are optional; `top_k` is 1-20, default 5.)

Response `200` (an **Answer**):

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

When the documents do not support an answer the API still returns `200` with `"supported": false`, an empty `citations` list and a `refusal_reason`:

```json
{
  "answer": "I couldn't find support for an answer in your documents.",
  "citations": [],
  "supported": false,
  "refusal_reason": "no_relevant_sources"
}
```

### Summary

`GET /documents/{id}/summary`: returns a summary of one of my documents, with key findings. Every finding has citations in the same format as `/query`. Needs the Bearer token.

Response `200` (a **Summary**):

```json
{
  "doc_id": 16,
  "summary": "A short summary of the document.",
  "key_findings": [
    {
      "statement": "The capital of Lesotho is Maseru.",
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
      ]
    }
  ]
}
```

| Status | When                                               |
| ------ | -------------------------------------------------- |
| `401`  | Missing or invalid token                           |
| `404`  | Document does not exist or belongs to someone else |
| `502`  | The AI could not produce a summary. Try again.     |

Each call asks the AI model, so it can take a few seconds.

### Health

`GET /health` returns `{"status": "ok"}` (no token needed).

## Citation format

Every citation has: `marker`, `doc_id`, `chunk_id`, `page` (nullable), `start_offset`, `end_offset`, `quote`.
`marker` is the number used inline in the answer text, e.g. `[1]`.

**To open a citation in the viewer:**

1. `GET /documents/{doc_id}` and read `full_text`.
2. Highlight `full_text.slice(start_offset, end_offset)`.
3. Show `page` if it is not `null`.

## Differences from the current frontend mock (`frontend/src/services/sourceService.js`)

| Mock                                           | Real API                                                                   |
| ---------------------------------------------- | -------------------------------------------------------------------------- |
| `id: 'src_001'` (string)                       | `id: 16` (integer)                                                         |
| `source_type: 'pdf' \| 'txt' \| 'md' \| 'url'` | `'pdf' \| 'docx' \| 'txt' \| 'md'`. URL sources are **not supported yet**. |
| Uploads accept `.pdf .txt .md`                 | Also accepts `.docx`. Max size 10 MB (same as the frontend).               |
| "Paste Text" tab                               | `POST /documents/text`                                                     |
| No auth                                        | Register or log in first, then send the Bearer token                       |

## Not built yet

- URL sources, OCR for scanned PDFs.
- `/query` currently uses a simple keyword placeholder until Person 3 (hybrid search) and Person 4 (DeepSeek) plug in. The response shape will not change.

### Research features (v2)

These endpoints power the 10 research features. The full list, the data model and the
fact-versus-opinion rules are in `docs/architecture.md`. JSON shapes are in
`backend/app/research_schemas.py`.

| Method + path                                                                                         | Feature                       |
| ----------------------------------------------------------------------------------------------------- | ----------------------------- |
| `POST /research/review`                                                                               | 1. Lecturer / reviewer mode   |
| `POST /tasks/extract`, `GET /tasks`, `PATCH /tasks/{id}`, `DELETE /tasks/{id}`                        | 2. Research sprint digest     |
| `POST /research/compare`                                                                              | 3. Consensus matrix           |
| `GET /documents/{id}` (UI slices `full_text` around the citation)                                     | 4. Quote-in-context inspector |
| `POST /research/viva`                                                                                 | 5. Viva simulator             |
| `POST /research/audit`                                                                                | 6. Method and bias audit      |
| `POST /briefs`, `GET /briefs`, `GET /briefs/{id}`, `POST /briefs/{id}/refresh`, `DELETE /briefs/{id}` | 7. Living briefs              |
| `POST /research/bridge`                                                                               | 8. External research bridge   |
| `POST /research/explain`                                                                              | 9. Explain at 3 levels        |
| `POST /research/graph`                                                                                | 10. Evidence graph            |

Every result keeps **facts** (with checked `citations` and a `grounding` label of
`direct_quote`, `paraphrase` or `synthesis`) apart from **opinions** (`{text, kind}`, never any
citations). AI endpoints return `503` when `DEEPSEEK_API_KEY` is missing and `502` when the AI
reply could not be used. `GET /health` also returns `ai_ready`.
