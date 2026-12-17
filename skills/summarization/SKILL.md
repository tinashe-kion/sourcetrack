---
name: summarization
description: Summarize one SourceTrack document with key findings that each cite their source. Handles long documents by summarizing groups of chunks first, then combining them. Use for document summaries and key findings.
---

# Summarization

## Purpose

Produce a short summary and a list of key findings for one document, where every finding can be traced to a quote.

## Steps

1. Split the document's chunks into groups that fit comfortably in context.
2. Map: summarize each group in 3 to 5 sentences using only its own text. Use the evidence-extraction skill to collect candidate findings with chunk_id and exact quote.
3. Reduce: combine the group summaries into one summary of at most 150 words. Merge duplicate findings and keep contradictions visible instead of choosing one.
4. Keep 3 to 7 key findings, each with at least one citation.

## Output format

Matches the Summary schema: `doc_id`, `summary`, and `key_findings`, each with a `statement` and `citations`.

## Verification rules

- Every finding needs at least one citation that passes the citation check.
- The summary may only say what the findings and group summaries support.
- When the document does not cover something, say so. Do not fill the gap.
- Use no outside knowledge.
