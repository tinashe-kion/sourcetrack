# SourceTrack architecture (v2)

This is the plan for the 10 new research features. The rule is simple: keep the existing app
(upload, chunk, retrieve, answer with verified citations) and add one small, readable piece per
feature on top of it.

## 1. How the pieces fit

```
Vue 3 (Vite, port 5173)
   |  fetch + Bearer token  (src/services/*.js only, never inside .vue files)
   v
FastAPI (port 8000)
   routers/  auth, documents, query, summary   (already there)
             research.py  -> review, compare, audit, viva, explain, graph, bridge
             tasks.py     -> research sprint digest (saved tasks)
             briefs.py    -> living research briefs + diffs
   app/ai/   client.py (DeepSeek), research.py (one helper used by every feature),
             grounding.py (checks quotes, labels fact vs opinion), tools.py (tool calling loop)
   app/references.py   approved outside sources (Wikipedia only)
   |
   v
PostgreSQL (Postgres.app locally, port 5432)  users, documents, chunks, tasks, briefs, brief_versions

mcp-server/server.py   MCP tools over the SAME database: list_sources, search_documents,
                       fetch_passage, search_references
agent/                 Claude Agent SDK research agent (running on DeepSeek) with MCP, hooks and subagents
skills/                reusable SKILL.md files (also loaded by Claude Code through .claude/skills)
main.py                one command that sets up and starts everything
```

## 2. Data model (PostgreSQL)

Existing tables stay as they are: `users`, `documents`, `chunks`.

| Table            | Columns                                                                                                               | Feature |
| ---------------- | --------------------------------------------------------------------------------------------------------------------- | ------- |
| `tasks`          | id, owner_id, title, kind (`question`, `verify`, `read`, `write`), status (`open`, `done`), citation JSON, created_at | 2       |
| `briefs`         | id, owner_id, question, created_at                                                                                    | 7       |
| `brief_versions` | id, brief_id, version, document_ids JSON, content JSON (facts + caveats), diff JSON, created_at                       | 7       |

Structured AI results are stored as JSON columns. This keeps the schema small and lets the JSON
shape grow without migrations.

## 3. Endpoints

All need `Authorization: Bearer <token>`. Every body that reads sources takes `document_ids`
(empty or missing means all of my sources).

| Method + path                                                                  | Feature | Returns                                                                            |
| ------------------------------------------------------------------------------ | ------- | ---------------------------------------------------------------------------------- |
| `POST /research/review`                                                        | 1       | `ReviewResult`: facts, critiques, verdict                                          |
| `POST /tasks/extract`                                                          | 2       | list of `Task` (saved)                                                             |
| `GET /tasks`, `PATCH /tasks/{id}`, `DELETE /tasks/{id}`                        | 2       | list / one `Task`                                                                  |
| `POST /research/compare`                                                       | 3       | `CompareResult`: agreements, contradictions, method_differences, changes_over_time |
| `GET /documents/{id}` (existing)                                               | 4       | full text, the UI slices it around the citation offsets                            |
| `POST /research/viva`                                                          | 5       | `VivaTurn`: feedback on the last answer + next question                            |
| `POST /research/audit`                                                         | 6       | `AuditResult`: sample, recency, scope, assumptions, bias cues, reliability         |
| `POST /briefs`, `GET /briefs`, `GET /briefs/{id}`, `POST /briefs/{id}/refresh` | 7       | `Brief` with versions and the latest diff                                          |
| `POST /research/bridge`                                                        | 8       | `BridgeResult`: answer from my sources, gap flag, outside references               |
| `POST /research/explain`                                                       | 9       | `ExplainResult`: three levels that share one citation list                         |
| `POST /research/graph`                                                         | 10      | `GraphResult`: conclusions, passages, documents, bottlenecks                       |

## 4. Keeping facts and opinions apart

This is enforced in three places, so it does not depend on the model behaving.

1. **Prompt.** Every research prompt asks for two separate lists: `facts` (each must carry
   evidence: a `chunk_id` and an exact quote) and `opinions` (the lecturer's view, which must
   never carry evidence).
2. **Schema and code check.** `app/ai/grounding.py` checks every quote word for word against
   the chunk it names. A fact whose quotes all fail is dropped (and counted in
   `dropped_facts`), so an unverified sentence can never show up as a fact. The code, not the
   model, then sets the label:
   - `direct_quote`: the statement contains the quote itself
   - `paraphrase`: one source passage, reworded
   - `synthesis`: two or more passages combined
   - opinions are always labelled `opinion` and have no citations
3. **UI state.** Facts and opinions are different arrays in the response and are drawn by
   different components (`FactList` and `OpinionList`). Opinions use an amber side border and
   the label "Reviewer opinion, not from your sources". Clicking any citation opens the
   Quote-in-Context inspector with the grounding label.

## 5. Anthropic exam concepts and where they live

| Concept            | Where                                                                                                                                                         |
| ------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Claude Agent SDK   | `agent/runner.py` + `agent/config.py`: a research agent (`python -m agent.runner "question"`), run on DeepSeek through its Anthropic-compatible API           |
| Claude Code        | `CLAUDE.md`, `.claude/settings.json` (Prettier hook after edits), `.claude/skills` links                                                                      |
| Skills             | `skills/summarization`, `evidence-extraction`, `critical-review`, `source-comparison`, `bias-audit`                                                           |
| Hooks              | `backend/app/agent_hooks.py` (PreToolUse validates the query, PostToolUse formats results)                                                                    |
| Subagents          | `agent/config.py` defines `summarizer`, `comparer` and `verifier` subagents                                                                                   |
| MCP                | `mcp-server/server.py` exposes the library and approved outside references                                                                                    |
| Tool calling       | `backend/app/ai/tools.py`: DeepSeek decides when to call `search_documents` or `search_references` (feature 8)                                                |
| Structured outputs | `backend/app/structured.py` validates every model reply against a Pydantic model and retries                                                                  |
| Context management | `gather_chunks()` keeps each prompt under a character budget, long documents are summarized in groups (map then reduce), the viva only sends the last 6 turns |

## 6. Phased build order

1. **Phase 1, foundation:** fix the frontend to match the real API (login, library, ask),
   `main.py`, local PostgreSQL. Result: a working app end to end.
2. **Phase 2, grounded analysis:** shared research helper and grounding check, then features 4
   (inspector), 1 (review), 3 (compare), 6 (audit), 9 (explain).
3. **Phase 3, saved research:** features 2 (tasks) and 7 (briefs and diffs) with their tables.
4. **Phase 4, interactive and graph:** features 5 (viva) and 10 (traceability graph).
5. **Phase 5, outside sources and agent:** feature 8 (tool calling + MCP references), the
   Claude Agent SDK research agent with subagents, new skills and the Claude Code hook.

## 7. Keeping DeepSeek token use low

| Measure                                                                                                                            | Where                                                        |
| ---------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------ |
| Short JSON example instead of full JSON Schema in every prompt, and one retry instead of two                                       | `backend/app/structured.py`                                  |
| Identical calls answered from memory (no second DeepSeek call)                                                                     | `backend/app/ai/client.py`                                   |
| Token use of every call written to the backend log                                                                                 | `backend/app/ai/client.py`                                   |
| Source budget of 9,000 characters per call, overlap between chunks sent only once                                                  | `backend/app/ai/research.py`                                 |
| Sources always in the same order, before the task, so DeepSeek's automatic context cache can bill repeats at the cached rate       | `backend/app/ai/research.py`                                 |
| Thinking mode off for every call                                                                                                   | `backend/app/ai/client.py`                                   |
| Viva sends only the last 4 turns                                                                                                   | `backend/app/routers/research.py`                            |
| Research bridge sends the answer and its quotes, not all passages again; tool results cut to 400 characters; at most 2 tool rounds | `backend/app/routers/research.py`, `backend/app/ai/tools.py` |
| Agent loads only the built-in tools it needs and stops after 8 turns                                                               | `agent/config.py`                                            |
