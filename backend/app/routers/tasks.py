"""Feature 2: Research Sprint Digest. Finds follow-up tasks in the sources and saves them."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..ai.grounding import Grounder
from ..ai.research import gather_chunks, run_research
from ..database import get_db
from ..models import Task, User
from ..research_schemas import ModelTaskList, SourcesRequest, TaskOut, TaskUpdate
from ..security import get_current_user

router = APIRouter(prefix="/tasks", tags=["tasks"])

EXTRACT_TASK = """Read the sources like a researcher planning next week's work. List 4 to 8 tasks:
- question: an open research question the sources raise but do not answer
- verify: a claim that should be checked against another source
- read: further reading or data the sources point to
- write: a next step for writing up the research
Each task needs a short title (start with a verb) and the evidence (chunk_id + exact quote)
that made you think of it. Return JSON: {"tasks": [{"title", "kind", "evidence"}]}"""


def _get_owned(db: Session, task_id: int, user: User) -> Task:
    task = db.get(Task, task_id)
    if task is None or task.owner_id != user.id:
        raise HTTPException(status_code=404, detail="Task not found")
    return task


@router.post("/extract", response_model=list[TaskOut], status_code=201)
def extract_tasks(req: SourcesRequest, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    chunks = gather_chunks(db, user.id, req.document_ids)
    result = run_research(EXTRACT_TASK, chunks, ModelTaskList)
    grounder = Grounder(chunks)
    saved = []
    for item in result.tasks:
        citation = grounder.citation(item.evidence.chunk_id, item.evidence.quote, marker=1)
        if citation is None:
            continue  # no proof in the sources, so we do not save it
        task = Task(
            owner_id=user.id,
            title=item.title.strip()[:500],
            kind=item.kind,
            citation=citation.model_dump(),
        )
        db.add(task)
        saved.append(task)
    db.commit()
    return saved


@router.get("", response_model=list[TaskOut])
def list_tasks(status: str | None = None, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    query = select(Task).where(Task.owner_id == user.id).order_by(Task.created_at.desc(), Task.id.desc())
    if status:
        query = query.where(Task.status == status)
    return db.scalars(query).all()


@router.patch("/{task_id}", response_model=TaskOut)
def update_task(task_id: int, body: TaskUpdate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    task = _get_owned(db, task_id, user)
    if body.title is not None:
        task.title = body.title.strip()
    if body.status is not None:
        task.status = body.status
    db.commit()
    return task


@router.delete("/{task_id}", status_code=204)
def delete_task(task_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    db.delete(_get_owned(db, task_id, user))
    db.commit()
