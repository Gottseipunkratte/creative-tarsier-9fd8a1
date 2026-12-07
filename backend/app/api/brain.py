from __future__ import annotations

from typing import Any, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.brain.service import SecondBrainService
from app.db.session import get_db
from app.models.phase4 import KnowledgeEntry

router = APIRouter()


class KnowledgeIn(BaseModel):
    title: str
    body: str = ""
    category: str = "allgemein"
    tags: list[str] = Field(default_factory=list)
    source_type: str = "manual"
    source_ref: Optional[str] = None
    employee_id: Optional[int] = None
    is_personal: bool = False


class LinkIn(BaseModel):
    from_entry_id: int
    to_entry_id: int
    relation: str = "related"


def _entry_out(entry: KnowledgeEntry) -> dict[str, Any]:
    return {
        "id": entry.id,
        "title": entry.title,
        "body": entry.body,
        "category": entry.category,
        "tags": entry.tags or [],
        "source_type": entry.source_type,
        "source_ref": entry.source_ref,
        "employee_id": entry.employee_id,
        "is_personal": entry.is_personal,
        "created_at": entry.created_at,
        "updated_at": entry.updated_at,
    }


@router.get("")
def list_knowledge(
    limit: int = Query(default=100, ge=1, le=500),
    db: Session = Depends(get_db),
) -> list[dict[str, Any]]:
    return [_entry_out(e) for e in SecondBrainService(db).list_entries(limit=limit)]


@router.post("")
def create_knowledge(payload: KnowledgeIn, db: Session = Depends(get_db)) -> dict[str, Any]:
    entry = SecondBrainService(db).create(**payload.model_dump())
    return _entry_out(entry)


@router.get("/search")
def search_knowledge(
    q: str = Query(min_length=1),
    category: Optional[str] = None,
    employee_id: Optional[int] = None,
    limit: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_db),
) -> list[dict[str, Any]]:
    return SecondBrainService(db).search(
        q, category=category, employee_id=employee_id, limit=limit
    )


@router.post("/links")
def create_link(payload: LinkIn, db: Session = Depends(get_db)) -> dict[str, Any]:
    link = SecondBrainService(db).link(
        payload.from_entry_id, payload.to_entry_id, payload.relation
    )
    return {
        "id": link.id,
        "from_entry_id": link.from_entry_id,
        "to_entry_id": link.to_entry_id,
        "relation": link.relation,
    }


@router.get("/personal/{employee_id}")
def personal_memory(
    employee_id: int,
    limit: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_db),
) -> list[dict[str, Any]]:
    from sqlalchemy import select

    rows = db.scalars(
        select(KnowledgeEntry)
        .where(
            KnowledgeEntry.employee_id == employee_id,
            KnowledgeEntry.is_personal.is_(True),
        )
        .order_by(KnowledgeEntry.id.desc())
        .limit(limit)
    ).all()
    return [_entry_out(e) for e in rows]


@router.get("/{entry_id}")
def get_knowledge(entry_id: int, db: Session = Depends(get_db)) -> dict[str, Any]:
    entry = db.get(KnowledgeEntry, entry_id)
    if entry is None:
        raise HTTPException(status_code=404, detail="Eintrag nicht gefunden")
    return _entry_out(entry)
