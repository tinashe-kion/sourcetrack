---
name: ponytail
description: SourceTrack clean-architecture, bite-sized implementation, and verification workflow skill.
---

# PonyTail Engineering & Code Quality Skill

## Purpose

Keep multi-developer monorepo work clean, modular, and verifiable without merge conflicts or unverified assumptions.

## Core Rules

1. **Single-Responsibility Modules:** Keep UI components, API clients, and service layers strictly separated. Never mix raw `fetch()` calls directly inside `.vue` templates.
2. **Contract-First Development:** Always match `docs/api-contract.md` and `docs/citation-format.md` shapes before writing UI or backend handlers.
3. **Explicit State Handling:** Every async operation must explicitly handle three states: `loading`, `error`, and `empty/success`.
4. **Bite-Sized Commits & PRs:** Scope each branch to a single GitHub issue (< 300 lines changed) and verify locally (`npm run dev` / `pytest`) before opening a PR.
5. **Consistent Formatting:** Format all JS, Vue, JSON, and Markdown files using the root `.prettierrc` rules before committing.
