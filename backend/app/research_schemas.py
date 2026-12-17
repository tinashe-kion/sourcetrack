"""JSON shapes for the 10 research features.

Two kinds of models live here:
- Model...  = what we ask DeepSeek to return (checked by structured.py)
- the rest  = what the API sends to the frontend, after the quotes were checked

The big rule: a Fact always has citations, an Opinion never does.
"""
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from .ai_schemas import Citation


# ---------- Building blocks the model fills in ----------
class Evidence(BaseModel):
    chunk_id: int
    quote: str = Field(description="Words copied exactly from that chunk")


class ModelFact(BaseModel):
    statement: str
    evidence: list[Evidence] = []


# ---------- Building blocks the API returns ----------
Grounding = Literal["direct_quote", "paraphrase", "synthesis"]


class Fact(BaseModel):
    statement: str
    citations: list[Citation]
    grounding: Grounding


class Opinion(BaseModel):
    text: str
    kind: str = "opinion"


class SourcesRequest(BaseModel):
    document_ids: list[int] | None = None


# ---------- 1. Lecturer / reviewer mode ----------
class ReviewRequest(SourcesRequest):
    draft: str = Field(min_length=1, max_length=20000)
    mode: Literal["lecturer", "reviewer"] = "lecturer"


class ModelCritique(BaseModel):
    issue_type: Literal[
        "weak_evidence", "unsupported_leap", "missing_counterargument", "overclaim", "other"
    ] = "other"
    excerpt: str = Field(default="", description="The part of the draft this is about")
    comment: str
    severity: Literal["high", "medium", "low"] = "medium"
    evidence: list[Evidence] = []


class ModelReview(BaseModel):
    verdict: Literal["strong", "mixed", "weak"] = "mixed"
    facts: list[ModelFact] = []
    critiques: list[ModelCritique] = []
    overall_opinion: str = ""


class Critique(BaseModel):
    issue_type: str
    excerpt: str
    comment: str
    severity: str
    citations: list[Citation] = []


class ReviewResult(BaseModel):
    verdict: str
    facts: list[Fact]
    critiques: list[Critique]
    opinions: list[Opinion]
    dropped_facts: int = 0


# ---------- 2. Research sprint digest (tasks) ----------
class ModelTask(BaseModel):
    title: str
    kind: Literal["question", "verify", "read", "write"] = "question"
    evidence: Evidence


class ModelTaskList(BaseModel):
    tasks: list[ModelTask] = []


class TaskOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    kind: str
    status: str
    citation: Citation | None
    created_at: datetime


class TaskUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=500)
    status: Literal["open", "done"] | None = None


# ---------- 3. Contradiction and consensus matrix ----------
class CompareRequest(SourcesRequest):
    topic: str = Field(min_length=1, max_length=500)


class ModelCompare(BaseModel):
    agreements: list[ModelFact] = []
    contradictions: list[ModelFact] = []
    method_differences: list[ModelFact] = []
    changes_over_time: list[ModelFact] = []
    analyst_note: str = ""


class CompareResult(BaseModel):
    agreements: list[Fact]
    contradictions: list[Fact]
    method_differences: list[Fact]
    changes_over_time: list[Fact]
    opinions: list[Opinion]
    dropped_facts: int = 0


# ---------- 5. Viva / oral defense ----------
class VivaMessage(BaseModel):
    role: Literal["examiner", "student"]
    text: str = Field(max_length=5000)


class VivaRequest(SourcesRequest):
    topic: str = Field(min_length=1, max_length=500)
    history: list[VivaMessage] = []


class ModelViva(BaseModel):
    score: int | None = Field(default=None, description="0 to 5 for the last answer, null if none")
    facts: list[ModelFact] = []
    critiques: list[str] = []
    next_question: str


class VivaTurn(BaseModel):
    score: int | None
    facts: list[Fact]
    opinions: list[Opinion]
    next_question: str


# ---------- 6. Methodology and bias audit ----------
class AuditRequest(BaseModel):
    document_id: int


class ModelAuditCheck(BaseModel):
    dimension: Literal["sample", "recency", "scope", "assumptions", "framing"]
    rating: Literal["ok", "concern", "unknown"] = "unknown"
    facts: list[ModelFact] = []
    assessment: str = ""


class ModelAudit(BaseModel):
    reliability: Literal["high", "medium", "low"] = "medium"
    checks: list[ModelAuditCheck] = []
    overall_opinion: str = ""


class AuditCheck(BaseModel):
    dimension: str
    rating: str
    facts: list[Fact]
    assessment: Opinion


class AuditResult(BaseModel):
    document_id: int
    title: str
    reliability: str
    checks: list[AuditCheck]
    opinions: list[Opinion]
    dropped_facts: int = 0


# ---------- 7. Living research brief ----------
class BriefCreate(SourcesRequest):
    question: str = Field(min_length=1, max_length=2000)


class ModelBrief(BaseModel):
    facts: list[ModelFact] = []
    caveats: list[str] = []
    overturned: list[str] = Field(default=[], description="Earlier facts the sources now contradict")


class BriefVersionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    version: int
    document_ids: list[int]
    content: dict
    diff: dict
    created_at: datetime


class BriefOut(BaseModel):
    id: int
    question: str
    created_at: datetime
    versions: list[BriefVersionOut]


# ---------- 8. External research bridge ----------
class BridgeRequest(SourcesRequest):
    question: str = Field(min_length=1, max_length=2000)


class Reference(BaseModel):
    title: str
    url: str
    extract: str
    source: str = "Wikipedia (approved outside source)"


class ModelBridge(BaseModel):
    gap: bool
    gap_description: str = ""
    supplementary_summary: str = ""


class BridgeResult(BaseModel):
    answer: str
    citations: list[Citation]
    supported: bool
    gap: bool
    gap_description: str
    references: list[Reference]
    supplementary_summary: Opinion | None = None
    tool_calls: list[str] = []


# ---------- 9. Explain at N levels ----------
class ExplainRequest(SourcesRequest):
    topic: str = Field(min_length=1, max_length=500)


class ModelCitationRef(BaseModel):
    marker: int
    chunk_id: int
    quote: str


class ModelLevel(BaseModel):
    level: Literal["executive", "peer", "plain"]
    text: str


class ModelExplain(BaseModel):
    citations: list[ModelCitationRef] = []
    levels: list[ModelLevel] = []


class Level(BaseModel):
    level: str
    title: str
    text: str


class ExplainResult(BaseModel):
    levels: list[Level]
    citations: list[Citation]


# ---------- 10. Claim-to-evidence graph ----------
class GraphRequest(SourcesRequest):
    question: str = Field(min_length=1, max_length=2000)


class ModelConclusion(BaseModel):
    statement: str
    supporting: list[Evidence] = []
    conflicting: list[Evidence] = []


class ModelGraph(BaseModel):
    conclusions: list[ModelConclusion] = []


class Conclusion(BaseModel):
    id: int
    statement: str
    supporting: list[Citation]
    conflicting: list[Citation]
    document_count: int
    strength: Literal["strong", "weak", "contested"]
    bottleneck: bool


class GraphDocument(BaseModel):
    id: int
    title: str


class GraphResult(BaseModel):
    conclusions: list[Conclusion]
    documents: list[GraphDocument]
