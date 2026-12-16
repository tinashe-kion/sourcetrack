from pydantic import BaseModel


class ModelCitation(BaseModel):
    marker: int
    chunk_id: int
    quote: str


class ModelAnswer(BaseModel):
    supported: bool
    answer: str = ""
    citations: list[ModelCitation] = []
    refusal_reason: str | None = None