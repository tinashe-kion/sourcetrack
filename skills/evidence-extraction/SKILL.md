---
name: evidence-extraction
description: Pull the passages from retrieved SourceTrack chunks that directly support a question or claim, with exact quotes and chunk ids. Use before writing any answer, summary or finding.
---

# Evidence Extraction

## Purpose

Find the exact words in the retrieved chunks that support a claim, so every statement in SourceTrack can be traced back to its source.

## Inputs

- A question or claim
- Retrieved chunks, each with chunk_id, doc_id, page and text

## Steps

1. Read the question or claim and note what would have to be true for it to be supported.
2. Scan every chunk and keep only passages that directly state or clearly imply it.
3. Copy each kept passage exactly as written. Never paraphrase inside a quote.
4. Record the chunk_id the quote came from.
5. If nothing qualifies, return no evidence. Do not stretch weak matches.

## Output format

JSON: `{"evidence": [{"chunk_id": 12, "quote": "exact words"}]}`. The list is empty when nothing supports the claim.

## Verification rules

- Every quote must appear word for word inside the chunk it names.
- Every chunk_id must be one of the retrieved chunks.
- Never join text from two chunks into one quote.
- Never add facts that are not in the chunks.
- Drop any quote that fails a rule above.

