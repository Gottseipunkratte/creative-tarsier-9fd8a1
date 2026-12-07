from __future__ import annotations

from typing import Any, Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.economy.service import EconomyService
from app.models.phase4 import EconomyLedger

router = APIRouter()


class EnableIn(BaseModel):
    enabled: bool


class LedgerIn(BaseModel):
    entry_type: str
    amount: float
    description: str = ""
    department_id: Optional[int] = None
    employee_id: Optional[int] = None


class TrainingIn(BaseModel):
    employee_id: int
    amount: float = Field(gt=0)
    description: str = "Schulung"


@router.get("/summary")
def economy_summary(db: Session = Depends(get_db)) -> dict[str, Any]:
    return EconomyService(db).summary()


@router.post("/enabled")
def set_enabled(payload: EnableIn, db: Session = Depends(get_db)) -> dict[str, Any]:
    svc = EconomyService(db)
    enabled = svc.set_enabled(payload.enabled)
    if enabled:
        svc.ensure_defaults()
    return svc.summary()


@router.get("/ledger")
def list_ledger(db: Session = Depends(get_db)) -> list[dict[str, Any]]:
    rows = db.scalars(select(EconomyLedger).order_by(EconomyLedger.id.desc()).limit(200)).all()
    return [
        {
            "id": r.id,
            "entry_type": r.entry_type,
            "amount": r.amount,
            "description": r.description,
            "department_id": r.department_id,
            "employee_id": r.employee_id,
            "created_at": r.created_at,
        }
        for r in rows
    ]


@router.post("/ledger")
def add_ledger(payload: LedgerIn, db: Session = Depends(get_db)) -> dict[str, Any]:
    try:
        entry = EconomyService(db).add_entry(**payload.model_dump())
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {
        "id": entry.id,
        "entry_type": entry.entry_type,
        "amount": entry.amount,
        "description": entry.description,
    }


@router.post("/salaries")
def pay_salaries(db: Session = Depends(get_db)) -> dict[str, Any]:
    ids = EconomyService(db).pay_salaries()
    return {"paid_entries": ids, "count": len(ids)}


@router.post("/training")
def pay_training(payload: TrainingIn, db: Session = Depends(get_db)) -> dict[str, Any]:
    try:
        entry = EconomyService(db).add_entry(
            entry_type="training",
            amount=-abs(payload.amount),
            description=payload.description,
            employee_id=payload.employee_id,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"id": entry.id, "amount": entry.amount}
