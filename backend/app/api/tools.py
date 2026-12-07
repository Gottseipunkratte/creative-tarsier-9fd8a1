from datetime import datetime, timezone
from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.entities import Employee, Task
from app.models.phase2 import ApprovalRequest, ToolInvocation
from app.services.logging import log_action
from app.tools.registry import registry
from app.websocket.hub import hub

router = APIRouter()


class ToolInvokeIn(BaseModel):
    employee_id: int
    tool_name: str
    arguments: dict[str, Any] = Field(default_factory=dict)
    task_id: int | None = None
    auto_approve: bool = False


class ApprovalDecisionIn(BaseModel):
    approve: bool
    note: str = ""


@router.get("")
def list_tools(employee_id: int | None = None, db: Session = Depends(get_db)) -> list[dict]:
    employee = db.get(Employee, employee_id) if employee_id else None
    return registry.list_tools(employee)


@router.post("/invoke")
async def invoke_tool(payload: ToolInvokeIn, db: Session = Depends(get_db)) -> dict:
    employee = db.get(Employee, payload.employee_id)
    if employee is None:
        raise HTTPException(status_code=404, detail="Mitarbeiter nicht gefunden")
    task = db.get(Task, payload.task_id) if payload.task_id else None
    result = await registry.invoke(
        db,
        employee=employee,
        tool_name=payload.tool_name,
        arguments=payload.arguments,
        task=task,
        auto_approve=payload.auto_approve,
    )
    return {
        "ok": result.ok,
        "data": result.data,
        "error": result.error,
        "requires_approval": result.requires_approval,
        "approval_id": result.approval_id,
    }


@router.get("/invocations")
def list_invocations(limit: int = 100, db: Session = Depends(get_db)) -> list[dict]:
    rows = db.scalars(select(ToolInvocation).order_by(ToolInvocation.id.desc()).limit(limit)).all()
    return [
        {
            "id": r.id,
            "employee_id": r.employee_id,
            "task_id": r.task_id,
            "tool_name": r.tool_name,
            "arguments": r.arguments,
            "result": r.result,
            "success": r.success,
            "created_at": r.created_at.isoformat() if r.created_at else None,
        }
        for r in rows
    ]


@router.get("/approvals")
def list_approvals(status: str | None = "pending", db: Session = Depends(get_db)) -> list[dict]:
    stmt = select(ApprovalRequest).order_by(ApprovalRequest.id.desc())
    if status:
        stmt = stmt.where(ApprovalRequest.status == status)
    rows = db.scalars(stmt.limit(100)).all()
    return [
        {
            "id": r.id,
            "employee_id": r.employee_id,
            "task_id": r.task_id,
            "tool_name": r.tool_name,
            "arguments": r.arguments,
            "reason": r.reason,
            "status": r.status,
            "created_at": r.created_at.isoformat() if r.created_at else None,
        }
        for r in rows
    ]


@router.post("/approvals/{approval_id}/decide")
async def decide_approval(
    approval_id: int, payload: ApprovalDecisionIn, db: Session = Depends(get_db)
) -> dict:
    approval = db.get(ApprovalRequest, approval_id)
    if approval is None:
        raise HTTPException(status_code=404, detail="Freigabeanfrage nicht gefunden")
    if approval.status != "pending":
        raise HTTPException(status_code=400, detail="Bereits entschieden")

    approval.status = "approved" if payload.approve else "rejected"
    approval.decided_by = "ceo"
    approval.decision_note = payload.note
    approval.decided_at = datetime.now(timezone.utc)
    db.commit()
    log_action(
        db,
        action="approval.decided",
        details={"approval_id": approval.id, "status": approval.status},
    )
    hub.broadcast_sync(
        {"type": "approval.decided", "payload": {"approval_id": approval.id, "status": approval.status}}
    )

    if payload.approve:
        employee = db.get(Employee, approval.employee_id)
        task = db.get(Task, approval.task_id) if approval.task_id else None
        if employee is None:
            raise HTTPException(status_code=400, detail="Mitarbeiter fehlt")
        result = await registry.invoke(
            db,
            employee=employee,
            tool_name=approval.tool_name,
            arguments=approval.arguments or {},
            task=task,
            job_id=approval.job_id,
            auto_approve=True,
            approval_id=approval.id,
        )
        return {
            "approval_status": approval.status,
            "execution": {
                "ok": result.ok,
                "data": result.data,
                "error": result.error,
            },
        }
    return {"approval_status": approval.status}