"""Sandbox für Programm-/Terminalausführung innerhalb von Mitarbeiter-Arbeitsbereichen."""

from __future__ import annotations

import os
import re
import shlex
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


_BLOCKED_BINARIES = {
    "sudo",
    "su",
    "mount",
    "umount",
    "chmod",
    "chown",
    "docker",
    "podman",
    "nsenter",
    "unshare",
}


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
    raw = relative.replace("\\", "/")
    if raw.startswith("~") or raw.startswith("/"):
        raise SandboxError("path_denied", "Absolute Pfade sind nicht erlaubt")
    rel = raw.lstrip("/")
    if ".." in Path(rel).parts:
        # auch wenn resolve greifen würde – klarer Fehler
        pass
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


def is_outside_employee_workspace(employee_id: int, relative: str) -> bool:
    rel = relative.replace("\\", "/").lstrip("/")
    return rel.startswith("projects/")


def assert_command_safe(employee_id: int, command: list[str]) -> None:
    """Verhindert offensichtliche Sandbox-Ausbrüche über absolute Pfade/Shell-Tricks."""
    if not command:
        raise SandboxError("invalid_command", "Leerer Befehl")
    joined = " ".join(command)
    if re.search(r"(^|\s)/(etc|proc|sys|dev|root|home)\b", joined):
        raise SandboxError("sandbox_escape", "Zugriff auf Systempfade ist in der Sandbox blockiert")
    if ".." in joined.split():
        raise SandboxError("sandbox_escape", "Pfad-Traversal (..) in Befehlen ist blockiert")

    # bash -lc "..."
    if len(command) >= 3 and command[0].endswith("bash") and command[1] in {"-lc", "-c"}:
        script = command[2]
        try:
            tokens = shlex.split(script)
        except ValueError as exc:
            raise SandboxError("invalid_command", f"Ungültiger Shell-Befehl: {exc}") from exc
        if tokens and tokens[0] in _BLOCKED_BINARIES:
            raise SandboxError("sandbox_escape", f"Befehl blockiert: {tokens[0]}")
        for token in tokens:
            if token.startswith("/") and not token.startswith(str(workspace_root(employee_id))):
                # Erlaube nur relative Ziele
                raise SandboxError(
                    "sandbox_escape",
                    "Absolute Pfade außerhalb des Arbeitsbereichs sind blockiert",
                )
        return

    binary = Path(command[0]).name
    if binary in _BLOCKED_BINARIES:
        raise SandboxError("sandbox_escape", f"Befehl blockiert: {binary}")
    for arg in command[1:]:
        if arg.startswith("/") and not str(arg).startswith(str(workspace_root(employee_id))):
            raise SandboxError(
                "sandbox_escape",
                "Absolute Pfade außerhalb des Arbeitsbereichs sind blockiert",
            )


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
    assert_command_safe(employee_id, command)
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