---
name: critical-review
description: Review a student's notes, hypothesis or draft argument against SourceTrack sources like a demanding lecturer. Flags weak evidence, unsupported leaps and missing counterarguments, and keeps source facts apart from the reviewer's opinion.
---

# Critical Review

## Purpose

Give honest, useful criticism of a draft while making it obvious which parts come from the
sources and which parts are the reviewer's own view.

## Steps

1. Read the draft and list each claim it makes.
2. For each claim, use the evidence-extraction skill to find what the sources really say.
3. Record those findings as **facts**, each with a chunk_id and an exact quote.
4. For each weak spot write a **critique**: `weak_evidence`, `unsupported_leap`,
   `missing_counterargument`, `overclaim` or `other`, plus the excerpt of the draft and a
   severity (`high`, `medium`, `low`).
5. Give a verdict (`strong`, `mixed`, `weak`) and 2 to 3 sentences of overall opinion.

## Output format

JSON matching `ModelReview` in `backend/app/research_schemas.py`:
`{"verdict", "facts": [{"statement", "evidence"}], "critiques": [...], "overall_opinion"}`

## Rules

- Facts always have evidence. Critiques and opinions never pretend to be from the sources.
- Quote the draft exactly in `excerpt`, so the student can find it.
- Be demanding but fair: say what is good as well as what is weak.
