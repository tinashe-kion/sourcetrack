"""Shared JSON shapes for answers, citations, summaries and findings.
The frontend (Person 1) and the AI pipeline (Person 4) both rely on these."""
from pydantic import BaseModel, Field


class Citation(BaseModel):
    marker: int = Field(description="Number used inline in the answer text, e.g. [1]")
    doc_id: int
    chunk_id: int
    page: int | None = Field(default=None, description="1-based page, null for DOCX/TXT/MD")
    start_offset: int = Field(description="Start index into the document's full_text")
    end_offset: int = Field(description="End index (exclusive) into the document's full_text")
    quote: str = Field(default="", description="The cited passage text")


class Answer(BaseModel):
    answer: str
    citations: list[Citation] = []
    supported: bool = Field(description="False when the sources do not support an answer")
    refusal_reason: str | None = None


class Finding(BaseModel):
    statement: str
    citations: list[Citation] = []


class Summary(BaseModel):
    doc_id: int
    summary: str
    key_findings: list[Finding] = []


class QueryRequest(BaseModel):
    question: str = Field(min_length=1, max_length=2000)
    document_ids: list[int] | None = None
    top_k: int = Field(default=5, ge=1, le=20)


class RetrievedChunk(BaseModel):
    chunk_id: int
    doc_id: int
    title: str
    page: int | None
    start_offset: int
    end_offset: int
    text: str
    score: float