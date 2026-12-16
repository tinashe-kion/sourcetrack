from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..ai.summarize import summarize_document
from ..ai_schemas import RetrievedChunk, Summary
from ..database import get_db
from ..models import Document, User
from ..security import get_current_user

router = APIRouter(tags=["summary"])


@router.get("/documents/{doc_id}/summary", response_model=Summary)
def get_summary(doc_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    doc = db.get(Document, doc_id)
    if doc is None or doc.owner_id != user.id:
        raise HTTPException(status_code=404, detail="Document not found")
    chunks = [
        RetrievedChunk(
            chunk_id=c.id, doc_id=doc.id, title=doc.title, page=c.page,
            start_offset=c.start_offset, end_offset=c.end_offset, text=c.text, score=1.0,
        )
        for c in doc.chunks
    ]
    try:
        return summarize_document(doc.id, chunks)
    except Exception:
        raise HTTPException(status_code=502, detail="The summary could not be generated. Try again.")