from __future__ import annotations

from typing import Any

from app.collaboration.service import CollaborationError, CollaborationService
from app.tools.base import ToolContext, ToolResult


def task_handoff(ctx: ToolContext, args: dict[str, Any]) -> ToolResult:
    if ctx.task is None:
        return ToolResult(ok=False, error="Keine Aufgabe im Kontext")
    to_id = args.get("to_employee_id")
    if to_id is None:
        return ToolResult(ok=False, error="to_employee_id erforderlich")
    try:
        data = CollaborationService(ctx.db).handoff(
            from_employee=ctx.employee,
            to_employee_id=int(to_id),
            task=ctx.task,
            note=str(args.get("note") or ""),
        )
        return ToolResult(ok=True, data=data)
    except CollaborationError as exc:
        return ToolResult(ok=False, error=f"{exc.code}: {exc.message}")


def task_ask(ctx: ToolContext, args: dict[str, Any]) -> ToolResult:
    if ctx.task is None:
        return ToolResult(ok=False, error="Keine Aufgabe im Kontext")
    to_id = args.get("to_employee_id")
    question = args.get("question")
    if to_id is None or not question:
        return ToolResult(ok=False, error="to_employee_id und question erforderlich")
    try:
        data = CollaborationService(ctx.db).ask_question(
            from_employee=ctx.employee,
            to_employee_id=int(to_id),
            task=ctx.task,
            question=str(question),
        )
        return ToolResult(ok=True, data=data)
    except CollaborationError as exc:
        return ToolResult(ok=False, error=f"{exc.code}: {exc.message}")


def task_qm_return(ctx: ToolContext, args: dict[str, Any]) -> ToolResult:
    if ctx.task is None:
        return ToolResult(ok=False, error="Keine Aufgabe im Kontext")
    feedback = args.get("feedback")
    if not feedback:
        return ToolResult(ok=False, error="feedback erforderlich")
    to_id = args.get("to_employee_id")
    try:
        data = CollaborationService(ctx.db).qm_return(
            from_employee=ctx.employee,
            task=ctx.task,
            feedback=str(feedback),
            to_employee_id=int(to_id) if to_id is not None else None,
        )
        return ToolResult(ok=True, data=data)
    except CollaborationError as exc:
        return ToolResult(ok=False, error=f"{exc.code}: {exc.message}")