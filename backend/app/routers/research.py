"""The research features that do not need their own table:
review (1), compare (3), viva (5), audit (6), bridge (8), explain (9), graph (10)."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..ai import tools
from ..ai.client import has_api_key
from ..ai.grounding import Grounder, remove_unknown_markers
from ..ai.research import gather_chunks, run_research
from ..database import get_db
from ..models import Document, User
from ..qa import answer_question
from ..research_schemas import (
    AuditCheck,
    AuditRequest,
    AuditResult,
    BridgeRequest,
    BridgeResult,
    CompareRequest,
    CompareResult,
    Conclusion,
    Critique,
    ExplainRequest,
    ExplainResult,
    GraphDocument,
    GraphRequest,
    GraphResult,
    Level,
    ModelAudit,
    ModelBridge,
    ModelCompare,
    ModelExplain,
    ModelGraph,
    ModelReview,
    ModelViva,
    Opinion,
    Reference,
    ReviewRequest,
    ReviewResult,
    VivaRequest,
    VivaTurn,
)
from ..retrieval import retrieve
from ..security import get_current_user
from ..structured import parse_structured

router = APIRouter(prefix="/research", tags=["research"])

VIVA_TURNS_TO_KEEP = 4  # token saving: only the latest turns go to DeepSeek
LEVEL_TITLES = {
    "executive": "Executive summary",
    "peer": "Domain peer",
    "plain": "Plain language",
}


def opinion_list(text: str, kind: str = "opinion") -> list[Opinion]:
    return [Opinion(text=text.strip(), kind=kind)] if text.strip() else []


# ---------- 1. Seminar lecturer and critical reviewer ----------
@router.post("/review", response_model=ReviewResult)
def review(req: ReviewRequest, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    chunks = gather_chunks(db, user.id, req.document_ids, topic=req.draft)
    persona = (
        "a demanding seminar lecturer marking a student's work"
        if req.mode == "lecturer"
        else "a critical peer reviewer for a journal"
    )
    task = f"""Act as {persona}. Evaluate the draft below against the sources.
- facts: what the sources actually say about the draft's claims (with evidence).
- critiques: each weak spot in the draft. issue_type is weak_evidence, unsupported_leap,
  missing_counterargument, overclaim or other. excerpt is the exact part of the draft.
  comment is your opinion. Add evidence only if a source passage shows the problem.
- verdict: strong, mixed or weak.
- overall_opinion: 2-3 sentences of honest editorial commentary.
Return JSON with keys verdict, facts, critiques, overall_opinion."""
    result = run_research(task, chunks, ModelReview, extra=f"<draft>\n{req.draft}\n</draft>")
    grounder = Grounder(chunks)
    facts = grounder.facts(result.facts)
    critiques = [
        Critique(
            issue_type=c.issue_type,
            excerpt=c.excerpt,
            comment=c.comment,
            severity=c.severity,
            citations=grounder.citations(c.evidence),
        )
        for c in result.critiques
    ]
    return ReviewResult(
        verdict=result.verdict,
        facts=facts,
        critiques=critiques,
        opinions=opinion_list(result.overall_opinion, req.mode),
        dropped_facts=grounder.dropped,
    )


# ---------- 3. Contradiction and consensus matrix ----------
@router.post("/compare", response_model=CompareResult)
def compare(req: CompareRequest, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    chunks = gather_chunks(db, user.id, req.document_ids, topic=req.topic)
    task = f"""Compare what the different documents say about: "{req.topic}".
Do not blend them into one smooth summary. Fill these lists:
- agreements: points two or more documents agree on (evidence from each document).
- contradictions: points where documents directly disagree (evidence from both sides).
- method_differences: differences in how the documents got their results.
- changes_over_time: views that changed between older and newer documents.
Each item is a fact with a statement and evidence. analyst_note is your own short opinion.
Return JSON with keys agreements, contradictions, method_differences, changes_over_time, analyst_note."""
    result = run_research(task, chunks, ModelCompare)
    grounder = Grounder(chunks)
    return CompareResult(
        agreements=grounder.facts(result.agreements),
        contradictions=grounder.facts(result.contradictions),
        method_differences=grounder.facts(result.method_differences),
        changes_over_time=grounder.facts(result.changes_over_time),
        opinions=opinion_list(result.analyst_note),
        dropped_facts=grounder.dropped,
    )


# ---------- 5. Socratic viva ----------
@router.post("/viva", response_model=VivaTurn)
def viva(req: VivaRequest, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    # Context management: only the last few turns go to the model.
    recent = req.history[-VIVA_TURNS_TO_KEEP:]
    last_answer = recent[-1].text if recent and recent[-1].role == "student" else ""
    chunks = gather_chunks(db, user.id, req.document_ids, topic=f"{req.topic} {last_answer}")
    transcript = "\n".join(f"{m.role.upper()}: {m.text}" for m in recent) or "(no questions yet)"
    task = f"""You are an examiner running an oral defence (viva) on: "{req.topic}".
If the student just answered, judge that answer against the sources:
- score: 0 (wrong) to 5 (excellent). Use null if there is no answer yet.
- facts: what the sources say that confirms or corrects the answer (with evidence).
- critiques: short opinions on weak explanations, gaps or vague wording.
Then write next_question: one probing follow-up question that tests a weak spot.
Return JSON with keys score, facts, critiques, next_question."""
    if not last_answer:
        # Token saving: before the first answer there is nothing to judge, only a question to ask.
        task += "\nThere is no answer yet: return score null, empty facts and critiques, and next_question."
    result = run_research(task, chunks, ModelViva, extra=f"<transcript>\n{transcript}\n</transcript>")
    grounder = Grounder(chunks)
    score = result.score if last_answer else None
    if score is not None:
        score = max(0, min(5, score))
    return VivaTurn(
        score=score,
        facts=grounder.facts(result.facts),
        opinions=[Opinion(text=c, kind="examiner") for c in result.critiques if c.strip()],
        next_question=result.next_question,
    )


# ---------- 6. Methodology and bias audit ----------
@router.post("/audit", response_model=AuditResult)
def audit(req: AuditRequest, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    doc = db.get(Document, req.document_id)
    if doc is None or doc.owner_id != user.id:
        raise HTTPException(status_code=404, detail="Document not found")
    topic = "sample method data participants year limitation scope assume bias funded survey study"
    chunks = gather_chunks(db, user.id, [doc.id], topic=topic)
    task = """Audit HOW this source supports its claims. Make one check for each dimension:
- sample: sample size and who or what was studied
- recency: how current the data is
- scope: where the findings stop applying
- assumptions: what the source takes for granted
- framing: loaded wording, one-sided framing or possible bias
For each check give rating (ok, concern or unknown), facts (with evidence from the text) and
assessment (your opinion). Then give reliability (high, medium or low) and overall_opinion.
Return JSON with keys reliability, checks, overall_opinion."""
    result = run_research(task, chunks, ModelAudit)
    grounder = Grounder(chunks)
    checks = [
        AuditCheck(
            dimension=c.dimension,
            rating=c.rating,
            facts=grounder.facts(c.facts),
            assessment=Opinion(text=c.assessment or "No assessment given.", kind="auditor"),
        )
        for c in result.checks
    ]
    return AuditResult(
        document_id=doc.id,
        title=doc.title,
        reliability=result.reliability,
        checks=checks,
        opinions=opinion_list(result.overall_opinion, "auditor"),
        dropped_facts=grounder.dropped,
    )


# ---------- 8. External research bridge (tool calling) ----------
@router.post("/bridge", response_model=BridgeResult)
def bridge(req: BridgeRequest, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    if not has_api_key():
        raise HTTPException(status_code=503, detail="Add your DeepSeek API key to the .env file to use the AI features.")
    chunks = retrieve(db, user.id, req.question, req.document_ids, 6)
    answer = answer_question(req.question, chunks)
    # Token saving: the gap check gets the answer and its quotes, not every source passage again.
    quotes = "\n".join(f"- {c.quote}" for c in answer.citations) or "(no quotes found)"
    prompt = (
        f"<question>\n{req.question}\n</question>\n\n"
        f"<answer_from_sources>\n{answer.answer}\n</answer_from_sources>\n\n"
        f"<quotes_used>\n{quotes}\n</quotes_used>"
    )
    try:
        text, found, calls = tools.run_bridge(prompt)
        result = parse_structured(text, ModelBridge)
    except Exception:
        raise HTTPException(status_code=502, detail="The AI service could not be reached. Try again.")
    return BridgeResult(
        answer=answer.answer,
        citations=answer.citations,
        supported=answer.supported,
        gap=result.gap or not answer.supported,
        gap_description=result.gap_description,
        references=[Reference(**r) for r in found],
        supplementary_summary=(
            Opinion(text=result.supplementary_summary, kind="outside_background")
            if result.supplementary_summary.strip()
            else None
        ),
        tool_calls=calls,
    )


# ---------- 9. Explain at N levels ----------
@router.post("/explain", response_model=ExplainResult)
def explain(req: ExplainRequest, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    chunks = gather_chunks(db, user.id, req.document_ids, topic=req.topic)
    task = f"""Explain what the sources say about "{req.topic}" at three levels:
- executive: 2-3 sentences for a busy decision maker.
- peer: a precise paragraph for an expert in the field, with the key numbers.
- plain: plain language with one everyday analogy (the analogy is yours, give it no marker).
First list the citations you will use (marker, chunk_id, exact quote). Then put markers like [1]
in the text of every level after each sourced claim. All levels share the same citations.
Return JSON with keys citations and levels (each level has level and text)."""
    result = run_research(task, chunks, ModelExplain)
    grounder = Grounder(chunks)
    citations = []
    for c in result.citations:
        checked = grounder.citation(c.chunk_id, c.quote, marker=c.marker)
        if checked and checked.marker not in {x.marker for x in citations}:
            citations.append(checked)
    allowed = {c.marker for c in citations}
    levels = [
        Level(
            level=lv.level,
            title=LEVEL_TITLES[lv.level],
            text=remove_unknown_markers(lv.text, allowed),
        )
        for lv in result.levels
    ]
    return ExplainResult(levels=levels, citations=citations)


# ---------- 10. Claim-to-evidence traceability graph ----------
@router.post("/graph", response_model=GraphResult)
def graph(req: GraphRequest, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    chunks = gather_chunks(db, user.id, req.document_ids, topic=req.question)
    task = f"""Answer "{req.question}" as 3 to 6 high-level conclusions.
For each conclusion list supporting evidence and conflicting evidence (chunk_id + exact quote).
Use evidence from as many different documents as honestly possible.
Return JSON with key conclusions (each has statement, supporting, conflicting)."""
    result = run_research(task, chunks, ModelGraph)
    grounder = Grounder(chunks)
    conclusions = []
    for number, item in enumerate(result.conclusions, start=1):
        supporting = grounder.citations(item.supporting)
        conflicting = grounder.citations(item.conflicting)
        if not supporting and not conflicting:
            continue
        doc_count = len({c.doc_id for c in supporting})
        if conflicting:
            strength = "contested"
        elif doc_count >= 2:
            strength = "strong"
        else:
            strength = "weak"
        conclusions.append(
            Conclusion(
                id=number,
                statement=item.statement,
                supporting=supporting,
                conflicting=conflicting,
                document_count=doc_count,
                strength=strength,
                bottleneck=doc_count == 1,
            )
        )
    used = {c.doc_id for x in conclusions for c in x.supporting + x.conflicting}
    titles = {c.doc_id: c.title for c in chunks}
    documents = [GraphDocument(id=d, title=titles[d]) for d in sorted(used)]
    return GraphResult(conclusions=conclusions, documents=documents)
