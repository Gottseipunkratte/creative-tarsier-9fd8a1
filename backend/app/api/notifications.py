from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.phase4 import Notification

router = APIRouter()


@router.get("")
def list_notifications(
    unread_only: bool = False,
    limit: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_db),
) -> list[dict[str, Any]]:
    stmt = select(Notification).order_by(Notification.id.desc()).limit(limit)
    if unread_only:
        stmt = select(Notification).where(Notification.is_read.is_(False)).order_by(
            Notification.id.desc()
        ).limit(limit)
    rows = db.scalars(stmt).all()
    return [
        {
            "id": n.id,
            "level": n.level,
            "title": n.title,
            "body": n.body,
            "is_read": n.is_read,
            "created_at": n.created_at,
        }
        for n in rows
    ]


@router.post("/{notification_id}/read")
def mark_read(notification_id: int, db: Session = Depends(get_db)) -> dict[str, Any]:
    row = db.get(Notification, notification_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Benachrichtigung nicht gefunden")
    row.is_read = True
    db.commit()
    return {"id": row.id, "is_read": True}


@router.post("/read-all")
def mark_all_read(db: Session = Depends(get_db)) -> dict[str, int]:
    rows = db.scalars(select(Notification).where(Notification.is_read.is_(False))).all()
    for row in rows:
        row.is_read = True
    db.commit()
    return {"updated": len(rows)}
