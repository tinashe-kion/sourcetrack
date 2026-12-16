from ..ai_schemas import Finding, RetrievedChunk, Summary
from ..structured import generate_structured
from .client import chat
from .model_output import FinalSummary, GroupSummary, ModelCitation
from .prompts import SUMMARY_SYSTEM_PROMPT, build_group_prompt, build_reduce_prompt
from .verify import build_citations

MAX_GROUP_CHARS = 6000
MAX_FINDINGS = 7
EMPTY_SUMMARY = "This document has no text to summarize."


def call_summary_model(prompt: str) -> str:
    return chat(
        [{"role": "system", "content": SUMMARY_SYSTEM_PROMPT}, {"role": "user", "content": prompt}],
        json_mode=True,
        max_tokens=2000,
    )


def group_chunks(chunks: list[RetrievedChunk], max_chars: int = MAX_GROUP_CHARS) -> list[list[RetrievedChunk]]:
    groups, current, size = [], [], 0
    for chunk in chunks:
        if current and size + len(chunk.text) > max_chars:
            groups.append(current)
            current, size = [], 0
        current.append(chunk)
        size += len(chunk.text)
    if current:
        groups.append(current)
    return groups


def verified_findings(result: GroupSummary, group: list[RetrievedChunk]) -> list[Finding]:
    findings = []
    for item in result.findings:
        raw = [ModelCitation(marker=1, chunk_id=item.chunk_id, quote=item.quote)]
        citations = build_citations(raw, group)
        if citations:
            findings.append(Finding(statement=item.statement, citations=citations))
    return findings


def unique(findings: list[Finding]) -> list[Finding]:
    seen, result = set(), []
    for finding in findings:
        key = finding.statement.strip().lower()
        if key not in seen:
            seen.add(key)
            result.append(finding)
    return result


def summarize_document(
    doc_id: int,
    chunks: list[RetrievedChunk],
    call_llm=None,
    max_group_chars: int = MAX_GROUP_CHARS,
) -> Summary:
    call = call_llm or call_summary_model
    if not chunks:
        return Summary(doc_id=doc_id, summary=EMPTY_SUMMARY, key_findings=[])
    ordered = sorted(chunks, key=lambda c: c.start_offset)
    partial_summaries, findings = [], []
    for group in group_chunks(ordered, max_group_chars):
        result = generate_structured(call, build_group_prompt(group), GroupSummary)
        partial_summaries.append(result.summary)
        findings.extend(verified_findings(result, group))
    if len(partial_summaries) == 1:
        summary = partial_summaries[0]
    else:
        reduced = generate_structured(call, build_reduce_prompt(partial_summaries), FinalSummary)
        summary = reduced.summary
    return Summary(doc_id=doc_id, summary=summary, key_findings=unique(findings)[:MAX_FINDINGS])