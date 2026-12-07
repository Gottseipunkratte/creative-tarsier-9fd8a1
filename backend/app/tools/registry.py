from __future__ import annotations

import inspect
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.entities import Employee, Task
from app.models.phase2 import ApprovalRequest, ToolInvocation
from app.security.permissions import has_permission
from app.services.logging import log_action
from app.sandbox.executor import is_outside_employee_workspace
from app.tools import collab_tools, design_tools, docs_tools, files_tools, git_tools, mcp_tools, web_tools
from app.tools.base import DANGEROUS_TOOLS, ToolContext, ToolResult, ToolSpec
from app.websocket.hub import hub


def _specs() -> list[ToolSpec]:
    return [
        ToolSpec("files.list", "Listet Dateien/Ordner im Arbeitsbereich", "files.read", handler=files_tools.files_list),
        ToolSpec("files.read", "Liest eine Datei", "files.read", handler=files_tools.files_read),
        ToolSpec("files.write", "Schreibt eine Datei", "files.write", handler=files_tools.files_write),
        ToolSpec("files.mkdir", "Erstellt einen Ordner", "files.write", handler=files_tools.files_mkdir),
        ToolSpec(
            "files.delete",
            "Löscht Datei/Ordner (Freigabe nötig)",
            "files.write",
            dangerous=True,
            handler=files_tools.files_delete,
        ),
        ToolSpec("docs.pdf", "Erzeugt eine PDF-Datei", "files.write", handler=docs_tools.docs_pdf),
        ToolSpec("docs.docx", "Erzeugt ein Word-Dokument", "files.write", handler=docs_tools.docs_docx),
        ToolSpec("docs.xlsx", "Erzeugt eine Excel-Datei", "files.write", handler=docs_tools.docs_xlsx),
        ToolSpec("docs.pptx", "Erzeugt eine Präsentation", "files.write", handler=docs_tools.docs_pptx),
        ToolSpec("git.init", "Initialisiert ein Git-Repo", "git", handler=git_tools.git_init),
        ToolSpec("git.status", "Git-Status", "git", handler=git_tools.git_status),
        ToolSpec("git.diff", "Git-Diff", "git", handler=git_tools.git_diff),
        ToolSpec("git.add", "Git add", "git", handler=git_tools.git_add),
        ToolSpec("git.commit", "Git commit", "git", handler=git_tools.git_commit),
        ToolSpec(
            "git.push",
            "Git push (Freigabe nötig)",
            "git",
            dangerous=True,
            handler=git_tools.git_push,
        ),
        ToolSpec(
            "terminal.run",
            "Befehl in Sandbox ausführen (Freigabe nötig)",
            "code.execute",
            dangerous=True,
            handler=git_tools.terminal_run,
        ),
        ToolSpec("web.fetch", "HTTP-GET auf URL", "web.search", handler=web_tools.web_fetch),
        ToolSpec("web.search", "Websuche", "web.search", handler=web_tools.web_search),
        ToolSpec(
            "web.publish",
            "Externe Veröffentlichung (Freigabe nötig)",
            "web.search",
            dangerous=True,
            handler=web_tools.web_publish,
        ),
        ToolSpec(
            "messenger.external",
            "Echte externe Nachricht (Freigabe nötig)",
            "messenger",
            dangerous=True,
            handler=web_tools.messenger_external,
        ),
        ToolSpec(
            "billing.spend",
            "Kostenpflichtige Aktion (Freigabe nötig)",
            "files.write",
            dangerous=True,
            handler=web_tools.billing_spend,
        ),
        ToolSpec(
            "image.generate",
            "Bild über Image-API erzeugen (Freigabe nötig)",
            "files.write",
            dangerous=True,
            handler=design_tools.image_generate,
        ),
        ToolSpec(
            "discord.scaffold",
            "Discord-Bot-Projektvorlage im Arbeitsbereich anlegen",
            "files.write",
            handler=design_tools.discord_bot_scaffold,
        ),
        ToolSpec("mcp.list", "Listet MCP-Server", "web.search", handler=mcp_tools.mcp_list_servers),
        ToolSpec("mcp.call", "Ruft MCP-Tool auf", "web.search", handler=mcp_tools.mcp_call),
        ToolSpec("task.handoff", "Aufgabe an anderen Mitarbeiter weitergeben", "messenger", handler=collab_tools.task_handoff),
        ToolSpec("task.ask", "Rückfrage an anderen Mitarbeiter", "messenger", handler=collab_tools.task_ask),
        ToolSpec(
            "task.qm_return",
            "QM: Ergebnis zur Überarbeitung zurückgeben",
            "messenger",
            handler=collab_tools.task_qm_return,
        ),
    ]


class ToolRegistry:
    def __init__(self) -> None:
        self._tools = {spec.name: spec for spec in _specs()}

    def list_tools(self, employee: Employee | None = None) -> list[dict[str, Any]]:
        items = []
        for spec in self._tools.values():
            if employee is not None and not has_permission(employee.permissions, spec.permission):
                continue
            items.append(
                {
                    "name": spec.name,
                    "description": spec.description,
                    "permission": spec.permission,
                    "dangerous": spec.dangerous or spec.name in DANGEROUS_TOOLS,
                }
            )
        return items

    def openai_tools_schema(self, employee: Employee) -> list[dict[str, Any]]:
        schema = []
        for item in self.list_tools(employee):
            schema.append(
                {
                    "type": "function",
                    "function": {
                        "name": item["name"].replace(".", "_"),
                        "description": item["description"],
                        "parameters": {"type": "object", "properties": {}, "additionalProperties": True},
                    },
                }
            )
        return schema

    async def invoke(
        self,
        db: Session,
        *,
        employee: Employee,
        tool_name: str,
        arguments: dict[str, Any],
        task: Task | None = None,
        job_id: int | None = None,
        auto_approve: bool = False,
        approval_id: int | None = None,
    ) -> ToolResult:
        spec = self._tools.get(tool_name)
        if spec is None:
            # allow underscore form from providers
            spec = self._tools.get(tool_name.replace("_", "."))
        if spec is None:
            return ToolResult(ok=False, error=f"Unbekanntes Tool: {tool_name}")
        canonical = spec.name

        if not has_permission(employee.permissions, spec.permission):
            return ToolResult(ok=False, error=f"Keine Berechtigung für {canonical} ({spec.permission})")

        dangerous = spec.dangerous or canonical in DANGEROUS_TOOLS
        # Änderungen außerhalb des persönlichen Arbeitsbereichs (projects/...) brauchen Freigabe
        path_arg = str((arguments or {}).get("path") or "")
        outside = bool(
            path_arg
            and is_outside_employee_workspace(employee.id, path_arg)
            and canonical
            in {
                "files.write",
                "files.mkdir",
                "files.delete",
                "docs.pdf",
                "docs.docx",
                "docs.xlsx",
                "docs.pptx",
            }
        )
        if outside:
            dangerous = True

        if dangerous and not auto_approve:
            if approval_id is not None:
                approval = db.get(ApprovalRequest, approval_id)
                if approval is None or approval.status != "approved":
                    return ToolResult(ok=False, error="Freigabe nicht erteilt")
            else:
                # bereits pending?
                stmt = (
                    select(ApprovalRequest)
                    .where(
                        ApprovalRequest.employee_id == employee.id,
                        ApprovalRequest.tool_name == canonical,
                        ApprovalRequest.status == "pending",
                    )
                    .order_by(ApprovalRequest.id.desc())
                )
                if task is not None:
                    stmt = stmt.where(ApprovalRequest.task_id == task.id)
                pending = db.scalars(stmt).first()
                reason = (
                    f"Änderung außerhalb Arbeitsbereich: {canonical}"
                    if outside
                    else f"Gefährliche Aktion: {canonical}"
                )
                if pending is None:
                    pending = ApprovalRequest(
                        employee_id=employee.id,
                        task_id=task.id if task else None,
                        job_id=job_id,
                        tool_name=canonical,
                        arguments=arguments,
                        reason=reason,
                        status="pending",
                    )
                    db.add(pending)
                    db.commit()
                    db.refresh(pending)
                    log_action(
                        db,
                        action="approval.requested",
                        actor_type="employee",
                        actor_id=str(employee.id),
                        details={
                            "approval_id": pending.id,
                            "tool": canonical,
                            "outside_workspace": outside,
                        },
                    )
                    hub.broadcast_sync(
                        {
                            "type": "approval.requested",
                            "payload": {
                                "approval_id": pending.id,
                                "tool": canonical,
                                "outside_workspace": outside,
                            },
                        }
                    )
                return ToolResult(
                    ok=False,
                    requires_approval=True,
                    approval_id=pending.id,
                    error="Freigabe erforderlich",
                    data={
                        "approval_id": pending.id,
                        "tool": canonical,
                        "outside_workspace": outside,
                    },
                )

        ctx = ToolContext(db=db, employee=employee, task=task, job_id=job_id, auto_approve=auto_approve)
        assert spec.handler is not None
        result = spec.handler(ctx, arguments or {})
        if inspect.isawaitable(result):
            result = await result

        invocation = ToolInvocation(
            employee_id=employee.id,
            task_id=task.id if task else None,
            job_id=job_id,
            tool_name=canonical,
            arguments=arguments or {},
            result={"ok": result.ok, "data": result.data, "error": result.error},
            success=result.ok,
            required_approval=False,
        )
        db.add(invocation)
        db.commit()
        hub.broadcast_sync(
            {
                "type": "tool.invoked",
                "payload": {
                    "tool": canonical,
                    "ok": result.ok,
                    "employee_id": employee.id,
                    "task_id": task.id if task else None,
                },
            }
        )
        return result


registry = ToolRegistry()