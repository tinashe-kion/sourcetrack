"""Feature 7: Living Research Brief. Each refresh saves a new version and a diff."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..ai.grounding import Grounder
from ..ai.research import gather_chunks, run_research
from ..database import get_db
from ..models import Brief, BriefVersion, User
from ..research_schemas import BriefCreate, BriefOut, ModelBrief, SourcesRequest
from ..security import get_current_user

router = APIRouter(prefix="/briefs", tags=["briefs"])


def _same(text: str) -> str:
    """Make two statements comparable: lower case, no extra spaces or end dot."""
    return " ".join(text.lower().split()).rstrip(".")


def make_diff(old: dict | None, new: dict, old_ids: list[int], new_ids: list[int], overturned: list[str]) -> dict:
    """Compare two versions of a brief. Plain set maths, no AI."""
    old = old or {"facts": [], "caveats": []}
    old_facts = {_same(f["statement"]): f["statement"] for f in old["facts"]}
    new_facts = {_same(f["statement"]): f["statement"] for f in new["facts"]}
    old_caveats = {_same(c): c for c in old["caveats"]}
    new_caveats = {_same(c): c for c in new["caveats"]}
    return {
        "added_documents": sorted(set(new_ids) - set(old_ids)),
        "removed_documents": sorted(set(old_ids) - set(new_ids)),
        "new_support": [new_facts[k] for k in new_facts if k not in old_facts],
        "dropped_support": [old_facts[k] for k in old_facts if k not in new_facts],
        "new_caveats": [new_caveats[k] for k in new_caveats if k not in old_caveats],
        "resolved_caveats": [old_caveats[k] for k in old_caveats if k not in new_caveats],
        "overturned": [old_facts[_same(o)] for o in overturned if _same(o) in old_facts],
    }


def build_version(db: Session, user: User, brief: Brief, document_ids: list[int] | None) -> BriefVersion:
    previous = brief.versions[-1] if brief.versions else None
    chunks = gather_chunks(db, user.id, document_ids, topic=brief.question)
    earlier = ""
    if previous:
        lines = "\n".join(f"- {f['statement']}" for f in previous.content["facts"])
        earlier = f"<earlier_brief>\n{lines}\n</earlier_brief>"
    task = f"""Write a research brief that answers: "{brief.question}".
- facts: 3 to 8 key points the sources support (each with evidence).
- caveats: limits, open questions or weak spots (your opinion, no evidence).
- overturned: copy any statement from <earlier_brief> that the sources now contradict.
Return JSON with keys facts, caveats, overturned."""
    result = run_research(task, chunks, ModelBrief, extra=earlier)
    grounder = Grounder(chunks)
    content = {
        "facts": [f.model_dump() for f in grounder.facts(result.facts)],
        "caveats": [c.strip() for c in result.caveats if c.strip()],
    }
    used_ids = sorted({c.doc_id for c in chunks})
    diff = make_diff(
        previous.content if previous else None,
        content,
        previous.document_ids if previous else [],
        used_ids,
        result.overturned,
    )
    version = BriefVersion(
        version=len(brief.versions) + 1, document_ids=used_ids, content=content, diff=diff
    )
    brief.versions.append(version)
    return version


def _get_owned(db: Session, brief_id: int, user: User) -> Brief:
    brief = db.get(Brief, brief_id)
    if brief is None or brief.owner_id != user.id:
        raise HTTPException(status_code=404, detail="Brief not found")
    return brief


@router.post("", response_model=BriefOut, status_code=201)
def create_brief(body: BriefCreate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    brief = Brief(owner_id=user.id, question=body.question.strip())
    build_version(db, user, brief, body.document_ids)
    db.add(brief)
    db.commit()
    return brief


@router.get("", response_model=list[BriefOut])
def list_briefs(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return db.scalars(
        select(Brief).where(Brief.owner_id == user.id).order_by(Brief.created_at.desc())
    ).all()


@router.get("/{brief_id}", response_model=BriefOut)
def get_brief(brief_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return _get_owned(db, brief_id, user)


@router.post("/{brief_id}/refresh", response_model=BriefOut)
def refresh_brief(
    brief_id: int, body: SourcesRequest, db: Session = Depends(get_db), user: User = Depends(get_current_user)
):
    brief = _get_owned(db, brief_id, user)
    build_version(db, user, brief, body.document_ids)
    db.commit()
    return brief


@router.delete("/{brief_id}", status_code=204)
def delete_brief(brief_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    db.delete(_get_owned(db, brief_id, user))
    db.commit()
