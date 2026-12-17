---
name: bias-audit
description: Audit how one SourceTrack document supports its claims. Checks sample, recency, scope, assumptions and framing, then rates reliability. Use for a source reliability and scope brief.
---

# Bias and Methodology Audit

## Purpose

Judge how far a source can be trusted, and for what, without repeating what it claims.

## Steps

1. Find passages about method: who or what was studied, how many, when, where, who paid.
2. Make one check for each dimension: `sample`, `recency`, `scope`, `assumptions`, `framing`.
3. For each check give a rating (`ok`, `concern`, `unknown`), facts with exact quotes, and an
   assessment in your own words.
4. Give overall reliability (`high`, `medium`, `low`) and a short opinion.

## Output format

JSON matching `ModelAudit` in `backend/app/research_schemas.py`.

## Rules

- If the source does not say (for example no sample size), rate it `unknown`, do not guess.
- Loaded words and missing counterarguments are framing cues. Quote them exactly.
- The assessment is opinion and is shown to the user with an opinion label.
