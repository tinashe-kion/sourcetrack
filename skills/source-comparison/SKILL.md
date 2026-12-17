---
name: source-comparison
description: Compare several SourceTrack documents on one topic and list agreements, direct contradictions, method differences and changes over time, each backed by quotes from every side. Use instead of a blended summary.
---

# Source Comparison

## Purpose

Show where sources agree and disagree, instead of hiding disagreement in one smooth summary.

## Steps

1. Collect passages on the topic from every document (equal space for each document).
2. Group the passages by sub-question.
3. For each group decide: agreement, contradiction, method difference or change over time.
4. Every item needs evidence from each document it mentions (chunk_id + exact quote).
5. Add one short analyst note as an opinion.

## Output format

JSON matching `ModelCompare` in `backend/app/research_schemas.py`.

## Rules

- A contradiction needs quotes from both sides.
- Note the year and sample size when they explain a difference.
- Never pick a winner inside a fact. Put any judgement in the analyst note.
