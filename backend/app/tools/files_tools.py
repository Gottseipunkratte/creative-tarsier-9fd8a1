from __future__ import annotations

from pathlib import Path
from typing import Any

from app.sandbox.executor import SandboxError, resolve_safe_path, workspace_root
from app.tools.base import ToolContext, ToolResult


def files_list(ctx: ToolContext, args: dict[str, Any]) -> ToolResult:
    relative = args.get("path") or "."
    try:
        path = resolve_safe_path(ctx.employee.id, relative)
    except SandboxError as exc:
        return ToolResult(ok=False, error=f"{exc.code}: {exc.message}")
    if not path.exists():
        return ToolResult(ok=False, error="Pfad nicht gefunden")
    if path.is_file():
        return ToolResult(ok=True, data={"type": "file", "path": relative, "size": path.stat().st_size})
    entries = []
    for child in sorted(path.iterdir()):
        entries.append(
            {
                "name": child.name,
                "type": "dir" if child.is_dir() else "file",
                "size": child.stat().st_size if child.is_file() else None,
            }
        )
    return ToolResult(ok=True, data={"path": relative, "entries": entries})


def files_read(ctx: ToolContext, args: dict[str, Any]) -> ToolResult:
    relative = args.get("path")
    if not relative:
        return ToolResult(ok=False, error="path erforderlich")
    try:
        path = resolve_safe_path(ctx.employee.id, relative)
    except SandboxError as exc:
        return ToolResult(ok=False, error=f"{exc.code}: {exc.message}")
    if not path.is_file():
        return ToolResult(ok=False, error="Datei nicht gefunden")
    max_bytes = int(args.get("max_bytes") or 200_000)
    data = path.read_bytes()[:max_bytes]
    try:
        text = data.decode("utf-8")
        return ToolResult(ok=True, data={"path": relative, "content": text, "encoding": "utf-8"})
    except UnicodeDecodeError:
        return ToolResult(
            ok=True,
            data={"path": relative, "content_base64": data.hex(), "encoding": "binary-hex", "bytes": len(data)},
        )


def files_write(ctx: ToolContext, args: dict[str, Any]) -> ToolResult:
    relative = args.get("path")
    content = args.get("content")
    if not relative or content is None:
        return ToolResult(ok=False, error="path und content erforderlich")
    try:
        path = resolve_safe_path(ctx.employee.id, relative)
    except SandboxError as exc:
        return ToolResult(ok=False, error=f"{exc.code}: {exc.message}")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(str(content), encoding="utf-8")
    return ToolResult(ok=True, data={"path": relative, "bytes": path.stat().st_size})


def files_mkdir(ctx: ToolContext, args: dict[str, Any]) -> ToolResult:
    relative = args.get("path")
    if not relative:
        return ToolResult(ok=False, error="path erforderlich")
    try:
        path = resolve_safe_path(ctx.employee.id, relative)
    except SandboxError as exc:
        return ToolResult(ok=False, error=f"{exc.code}: {exc.message}")
    path.mkdir(parents=True, exist_ok=True)
    return ToolResult(ok=True, data={"path": relative})


def files_delete(ctx: ToolContext, args: dict[str, Any]) -> ToolResult:
    relative = args.get("path")
    if not relative:
        return ToolResult(ok=False, error="path erforderlich")
    try:
        path = resolve_safe_path(ctx.employee.id, relative)
    except SandboxError as exc:
        return ToolResult(ok=False, error=f"{exc.code}: {exc.message}")
    if not path.exists():
        return ToolResult(ok=False, error="Pfad nicht gefunden")
    if path.is_dir():
        import shutil

        shutil.rmtree(path)
    else:
        path.unlink()
    return ToolResult(ok=True, data={"deleted": relative})


def ensure_workspace(employee_id: int) -> Path:
    return workspace_root(employee_id)