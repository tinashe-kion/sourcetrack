from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..ai_schemas import Answer, QueryRequest
from ..database import get_db
from ..models import User
from ..qa import answer_question
from ..retrieval import retrieve
from ..security import get_current_user
from ..validation import ValidationFailure, clean_query

router = APIRouter(tags=["query"])


@router.post("/query", response_model=Answer)
def query(req: QueryRequest, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    try:
        question = clean_query(req.question)
    except ValidationFailure as e:
        raise HTTPException(status_code=e.status_code, detail=str(e))
    chunks = retrieve(db, user.id, question, req.document_ids, req.top_k)
    return answer_question(question, chunks)