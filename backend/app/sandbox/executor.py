"""Sandbox für Programm-/Terminalausführung innerhalb von Mitarbeiter-Arbeitsbereichen."""

from __future__ import annotations

import os
import subprocess
from dataclasses import dataclass
from pathlib import Path

from app.config import get_settings


class SandboxError(Exception):
    def __init__(self, code: str, message: str) -> None:
        self.code = code
        self.message = message
        super().__init__(message)


@dataclass
class SandboxResult:
    exit_code: int
    stdout: str
    stderr: str
    timed_out: bool = False


def workspace_root(employee_id: int) -> Path:
    path = get_settings().data_dir / "workspaces" / str(employee_id)
    path.mkdir(parents=True, exist_ok=True)
    return path.resolve()


def project_root(project_id: int | None = None) -> Path:
    base = get_settings().data_dir / "projects"
    if project_id is None:
        path = base / "shared"
    else:
        path = base / str(project_id)
    path.mkdir(parents=True, exist_ok=True)
    return path.resolve()


def resolve_safe_path(employee_id: int, relative: str, *, allow_projects: bool = True) -> Path:
    """Resolve path under employee workspace or shared projects. Blocks path traversal."""
    rel = relative.replace("\\", "/").lstrip("/")
    if rel.startswith("projects/") and allow_projects:
        candidate = (get_settings().data_dir / rel).resolve()
        projects = (get_settings().data_dir / "projects").resolve()
        if projects not in candidate.parents and candidate != projects:
            raise SandboxError("path_denied", "Pfad liegt außerhalb der Projektbereiche")
        return candidate

    root = workspace_root(employee_id)
    candidate = (root / rel).resolve()
    if root not in candidate.parents and candidate != root:
        raise SandboxError("path_denied", "Pfad liegt außerhalb des Mitarbeiter-Arbeitsbereichs")
    return candidate


def run_in_sandbox(
    employee_id: int,
    command: list[str],
    *,
    cwd_relative: str = ".",
    timeout_sec: float = 30.0,
    env_extra: dict[str, str] | None = None,
    network: bool = False,
) -> SandboxResult:
    if not command:
        raise SandboxError("invalid_command", "Leerer Befehl")
    cwd = resolve_safe_path(employee_id, cwd_relative)
    if not cwd.exists():
        cwd.mkdir(parents=True, exist_ok=True)
    if not cwd.is_dir():
        raise SandboxError("invalid_cwd", "Arbeitsverzeichnis ist keine Ordnerangabe")

    env = {
        "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
        "HOME": str(workspace_root(employee_id)),
        "LANG": "C.UTF-8",
        "PYTHONDONTWRITEBYTECODE": "1",
    }
    if env_extra:
        env.update(env_extra)
    if not network:
        env["NO_NETWORK"] = "1"

    try:
        completed = subprocess.run(
            command,
            cwd=str(cwd),
            env=env,
            capture_output=True,
            text=True,
            timeout=timeout_sec,
            check=False,
        )
        return SandboxResult(
            exit_code=completed.returncode,
            stdout=(completed.stdout or "")[-20_000:],
            stderr=(completed.stderr or "")[-20_000:],
        )
    except subprocess.TimeoutExpired as exc:
        return SandboxResult(
            exit_code=-1,
            stdout=(exc.stdout or "") if isinstance(exc.stdout, str) else "",
            stderr="Zeitüberschreitung in der Sandbox",
            timed_out=True,
        )
    except FileNotFoundError as exc:
        raise SandboxError("command_not_found", f"Befehl nicht gefunden: {command[0]}") from exc
    except OSError as exc:
        raise SandboxError("sandbox_os_error", str(exc)) from exc