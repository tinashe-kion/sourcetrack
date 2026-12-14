import os

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..chunking import chunk_pages
from ..database import get_db
from ..extraction import ExtractionError, clean_text, extract_pages
from ..models import Chunk, Document, User
from ..schemas import ChunkOut, DocumentDetail, DocumentOut, TagsUpdate, TextSourceIn
from ..security import get_current_user
from ..validation import ValidationFailure, validate_upload

router = APIRouter(prefix="/documents", tags=["documents"])


def _parse_tags(raw: str) -> list[str]:
    tags: list[str] = []
    for t in raw.split(","):
        t = t.strip().lower()[:30]
        if t and t not in tags:
            tags.append(t)
    return tags[:10]


def _get_owned(db: Session, doc_id: int, user: User) -> Document:
    doc = db.get(Document, doc_id)
    if doc is None or doc.owner_id != user.id:
        raise HTTPException(status_code=404, detail="Document not found")
    return doc


def _store(db: Session, user: User, *, title: str, source_type: str, size_bytes: int,
           pages: list, page_count: int, tags: list[str]) -> Document:
    full_text, chunks = chunk_pages(pages)
    doc = Document(
        owner_id=user.id, title=title, source_type=source_type, size_bytes=size_bytes,
        page_count=page_count, chunk_count=len(chunks), tags=tags,
        status="ready", full_text=full_text,
    )
    doc.chunks = [
        Chunk(chunk_index=c.index, page=c.page, start_offset=c.start_offset,
              end_offset=c.end_offset, text=c.text)
        for c in chunks
    ]
    db.add(doc)
    db.commit()
    return doc


@router.post("", response_model=DocumentOut, status_code=201)
def upload_document(
    file: UploadFile = File(...),
    tags: str = Form(""),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    data = file.file.read()
    title = os.path.basename(file.filename or "upload")
    try:
        source_type = validate_upload(title, len(data))
    except ValidationFailure as e:
        raise HTTPException(status_code=e.status_code, detail=str(e))
    try:
        pages, page_count = extract_pages(data, source_type)
    except ExtractionError as e:
        raise HTTPException(status_code=422, detail=str(e))
    return _store(db, user, title=title, source_type=source_type, size_bytes=len(data),
                  pages=pages, page_count=page_count, tags=_parse_tags(tags))


@router.post("/text", response_model=DocumentOut, status_code=201)
def add_text_source(
    body: TextSourceIn,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    text = clean_text(body.content)
    if not text:
        raise HTTPException(status_code=400, detail="The text is empty.")
    return _store(db, user, title=body.title.strip() or "Pasted note", source_type="txt",
                  size_bytes=len(text.encode()), pages=[(None, text)], page_count=1,
                  tags=_parse_tags(",".join(body.tags)))


@router.get("", response_model=list[DocumentOut])
def list_documents(
    tag: str | None = Query(default=None),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    docs = db.scalars(
        select(Document).where(Document.owner_id == user.id).order_by(Document.uploaded_at.desc())
    ).all()
    if tag:
        docs = [d for d in docs if tag.lower() in (d.tags or [])]
    return docs


@router.get("/{doc_id}", response_model=DocumentDetail)
def get_document(doc_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return _get_owned(db, doc_id, user)


@router.get("/{doc_id}/chunks", response_model=list[ChunkOut])
def list_chunks(doc_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return _get_owned(db, doc_id, user).chunks


@router.get("/{doc_id}/chunks/{chunk_id}", response_model=ChunkOut)
def get_chunk(doc_id: int, chunk_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    _get_owned(db, doc_id, user)
    chunk = db.get(Chunk, chunk_id)
    if chunk is None or chunk.document_id != doc_id:
        raise HTTPException(status_code=404, detail="Chunk not found")
    return chunk


@router.put("/{doc_id}/tags", response_model=DocumentOut)
def update_tags(doc_id: int, body: TagsUpdate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    doc = _get_owned(db, doc_id, user)
    doc.tags = _parse_tags(",".join(body.tags))
    db.commit()
    return doc


@router.delete("/{doc_id}", status_code=204)
def delete_document(doc_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    doc = _get_owned(db, doc_id, user)
    db.delete(doc)
    db.commit()