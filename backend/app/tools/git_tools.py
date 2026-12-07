from __future__ import annotations

from typing import Any

from app.sandbox.executor import SandboxError, resolve_safe_path, run_in_sandbox
from app.tools.base import ToolContext, ToolResult


def _repo_cwd(args: dict[str, Any]) -> str:
    return str(args.get("cwd") or ".")


def git_status(ctx: ToolContext, args: dict[str, Any]) -> ToolResult:
    result = run_in_sandbox(ctx.employee.id, ["git", "status", "--porcelain", "-b"], cwd_relative=_repo_cwd(args))
    return ToolResult(
        ok=result.exit_code == 0,
        data={"stdout": result.stdout, "stderr": result.stderr, "exit_code": result.exit_code},
        error=None if result.exit_code == 0 else result.stderr or "git status fehlgeschlagen",
    )


def git_diff(ctx: ToolContext, args: dict[str, Any]) -> ToolResult:
    result = run_in_sandbox(ctx.employee.id, ["git", "diff"], cwd_relative=_repo_cwd(args))
    return ToolResult(
        ok=result.exit_code == 0,
        data={"stdout": result.stdout, "stderr": result.stderr, "exit_code": result.exit_code},
        error=None if result.exit_code == 0 else result.stderr or "git diff fehlgeschlagen",
    )


def git_add(ctx: ToolContext, args: dict[str, Any]) -> ToolResult:
    paths = args.get("paths") or ["."]
    if isinstance(paths, str):
        paths = [paths]
    cmd = ["git", "add", "--"] + [str(p) for p in paths]
    result = run_in_sandbox(ctx.employee.id, cmd, cwd_relative=_repo_cwd(args))
    return ToolResult(
        ok=result.exit_code == 0,
        data={"stdout": result.stdout, "stderr": result.stderr, "exit_code": result.exit_code},
        error=None if result.exit_code == 0 else result.stderr or "git add fehlgeschlagen",
    )


def git_commit(ctx: ToolContext, args: dict[str, Any]) -> ToolResult:
    message = args.get("message")
    if not message:
        return ToolResult(ok=False, error="message erforderlich")
    # lokale Identität nur in Sandbox
    run_in_sandbox(
        ctx.employee.id,
        ["git", "config", "user.email", f"employee{ctx.employee.id}@firma.local"],
        cwd_relative=_repo_cwd(args),
    )
    run_in_sandbox(
        ctx.employee.id,
        ["git", "config", "user.name", f"{ctx.employee.first_name} {ctx.employee.last_name}"],
        cwd_relative=_repo_cwd(args),
    )
    result = run_in_sandbox(
        ctx.employee.id,
        ["git", "commit", "-m", str(message)],
        cwd_relative=_repo_cwd(args),
    )
    return ToolResult(
        ok=result.exit_code == 0,
        data={"stdout": result.stdout, "stderr": result.stderr, "exit_code": result.exit_code},
        error=None if result.exit_code == 0 else result.stderr or "git commit fehlgeschlagen",
    )


def git_init(ctx: ToolContext, args: dict[str, Any]) -> ToolResult:
    result = run_in_sandbox(ctx.employee.id, ["git", "init"], cwd_relative=_repo_cwd(args))
    return ToolResult(
        ok=result.exit_code == 0,
        data={"stdout": result.stdout, "stderr": result.stderr, "exit_code": result.exit_code},
        error=None if result.exit_code == 0 else result.stderr or "git init fehlgeschlagen",
    )


def git_push(ctx: ToolContext, args: dict[str, Any]) -> ToolResult:
    remote = str(args.get("remote") or "origin")
    branch = str(args.get("branch") or "HEAD")
    result = run_in_sandbox(
        ctx.employee.id,
        ["git", "push", remote, branch],
        cwd_relative=_repo_cwd(args),
        timeout_sec=60.0,
        network=True,
    )
    return ToolResult(
        ok=result.exit_code == 0,
        data={"stdout": result.stdout, "stderr": result.stderr, "exit_code": result.exit_code},
        error=None if result.exit_code == 0 else result.stderr or "git push fehlgeschlagen",
    )


def terminal_run(ctx: ToolContext, args: dict[str, Any]) -> ToolResult:
    command = args.get("command")
    if not command:
        return ToolResult(ok=False, error="command erforderlich")
    if isinstance(command, str):
        cmd = ["bash", "-lc", command]
    else:
        cmd = [str(c) for c in command]
    # Blockiere offensichtliche Escapes aus dem Workspace
    cwd = str(args.get("cwd") or ".")
    try:
        resolve_safe_path(ctx.employee.id, cwd)
    except SandboxError as exc:
        return ToolResult(ok=False, error=f"{exc.code}: {exc.message}")
    timeout = float(args.get("timeout_sec") or 30)
    try:
        result = run_in_sandbox(
            ctx.employee.id,
            cmd,
            cwd_relative=cwd,
            timeout_sec=timeout,
            network=bool(args.get("network") or False),
        )
    except SandboxError as exc:
        return ToolResult(ok=False, error=f"{exc.code}: {exc.message}")
    return ToolResult(
        ok=result.exit_code == 0 and not result.timed_out,
        data={
            "stdout": result.stdout,
            "stderr": result.stderr,
            "exit_code": result.exit_code,
            "timed_out": result.timed_out,
        },
        error=("Zeitüberschreitung" if result.timed_out else None)
        if result.exit_code == 0
        else (result.stderr or f"exit {result.exit_code}"),
    )