from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.backup.service import BackupError, create_backup, list_backups, restore_backup
from app.db.session import get_db

router = APIRouter()


class RestoreIn(BaseModel):
    filename: str


class BackupCreateIn(BaseModel):
    label: str | None = None


@router.get("")
def api_list_backups() -> list[dict[str, Any]]:
    return list_backups()


@router.post("")
def api_create_backup(payload: BackupCreateIn | None = None, db: Session = Depends(get_db)) -> dict[str, Any]:
    try:
        return create_backup(label=(payload.label if payload else None), db=db)
    except BackupError as exc:
        raise HTTPException(status_code=400, detail={"code": exc.code, "message": exc.message}) from exc


@router.post("/restore")
def api_restore_backup(payload: RestoreIn, db: Session = Depends(get_db)) -> dict[str, Any]:
    try:
        return restore_backup(payload.filename, db=db)
    except BackupError as exc:
        raise HTTPException(status_code=400, detail={"code": exc.code, "message": exc.message}) from exc
