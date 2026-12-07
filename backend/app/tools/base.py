from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable, Awaitable

from sqlalchemy.orm import Session

from app.models.entities import Employee, Task


@dataclass
class ToolContext:
    db: Session
    employee: Employee
    task: Task | None = None
    job_id: int | None = None
    auto_approve: bool = False


@dataclass
class ToolResult:
    ok: bool
    data: dict[str, Any] = field(default_factory=dict)
    error: str | None = None
    requires_approval: bool = False
    approval_id: int | None = None


@dataclass
class ToolSpec:
    name: str
    description: str
    permission: str
    dangerous: bool = False
    parameters: dict[str, Any] = field(default_factory=dict)
    handler: Callable[[ToolContext, dict[str, Any]], Awaitable[ToolResult] | ToolResult] | None = None


DANGEROUS_TOOLS = {
    "files.delete",
    "terminal.run",
    "git.push",
    "web.publish",
    "messenger.external",
    "billing.spend",
    "files.write_outside",
    "image.generate",
}