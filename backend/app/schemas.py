from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


# ---------- Auth ----------
class Credentials(BaseModel):
    email: str = Field(min_length=3, max_length=255)
    password: str = Field(min_length=8, max_length=128)


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"


# ---------- Documents (the frontend calls these "sources") ----------
class DocumentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    source_type: str
    size_bytes: int
    page_count: int
    chunk_count: int
    tags: list[str]
    status: str
    uploaded_at: datetime


class DocumentDetail(DocumentOut):
    full_text: str


class ChunkOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    document_id: int
    chunk_index: int
    page: int | None
    start_offset: int
    end_offset: int
    text: str


class TagsUpdate(BaseModel):
    tags: list[str]


class TextSourceIn(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    content: str = Field(min_length=1, max_length=1_000_000)
    tags: list[str] = []