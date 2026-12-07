"""Sandbox für Programmausführung – Ausbau in Phase 2."""

from pathlib import Path

from app.config import get_settings


def workspace_path(employee_id: int) -> Path:
    path = get_settings().data_dir / "workspaces" / str(employee_id)
    path.mkdir(parents=True, exist_ok=True)
    return path