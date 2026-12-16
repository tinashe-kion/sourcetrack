# SourceTrack — Repository & Engineering Guide

## Project Overview

SourceTrack is an AI-powered document analysis application that ingests documents, answers user questions, and provides verifiable inline citations linked to exact source snippets.

## Monorepo Structure

- `/frontend/` — Vue 3 (JavaScript, Vite, Vue Router) SPA
- `/backend/` — FastAPI REST API (`POST /sources/upload`, `POST /sources`, `GET /sources`, `POST /query`)
- `/backend/db/` — PostgreSQL schemas, migrations, and vector/chunk storage
- `/mcp-server/` — Model Context Protocol server exposing document search & citation tools
- `/ai/` — LLM orchestration, prompt templates, and citation verification logic
- `/skills/` — Reusable domain & workflow skills (including `ponytail`)
- `/agent/` — Autonomous agent runtime connecting MCP tools to query pipelines
- `/docs/` — Architecture notes, team workflow, API contracts, and citation formats

## Core Contracts

- **API Contract (`docs/api-contract.md`):**
  - `SourceDocument`: `{ id, title, source_type ('pdf'|'txt'|'md'|'url'), chunk_count, status ('ready'|'processing'|'error'), uploaded_at }`
  - `QueryRequest`: `{ question, source_ids }`
  - `QueryResponse`: `{ answer, citations }`
- **Citation Format (`docs/citation-format.md`):**
  - Inline markers in answers follow `[1]`, `[2]` 1-based indexing.
  - Each `Citation` object includes `{ id, index, source_id, source_title, location, snippet, full_context }`.

## Coding Standards & Git Workflow

- **Formatting:** Prettier is enforced across the repo (`.prettierrc`: single quotes, no semicolons, 2-space indentation, 100-char print width).
- **Branching:** Never commit directly to `main`. Create a descriptive branch (`feature/...`, `fix/...`, `chore/...`, `docs/...`).
- **Pull Requests:** Keep PRs under 300 lines, reference `Closes #<issue>` in the PR body, and use **Squash and merge** after peer review.
- **Custom Skills:** Follow `/skills/ponytail/SKILL.md` when organizing modular components, enforcing clean boundaries, and verifying tasks end-to-end.
