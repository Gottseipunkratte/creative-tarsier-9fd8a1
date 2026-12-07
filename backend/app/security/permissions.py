"""Standard-Berechtigungen für Mitarbeiter (Phase 1: Speicherung/Prüfung der Flags)."""

from __future__ import annotations

from typing import Any

DEFAULT_PERMISSIONS: dict[str, bool] = {
    "files.read": True,
    "files.write": False,
    "code.execute": False,
    "git": False,
    "web.search": False,
    "messenger": True,
    "approve.required": True,
}


def normalize_permissions(raw: dict[str, Any] | None) -> dict[str, bool]:
    base = dict(DEFAULT_PERMISSIONS)
    if not raw:
        return base
    for key, value in raw.items():
        base[key] = bool(value)
    return base


def has_permission(permissions: dict[str, Any] | None, flag: str) -> bool:
    normalized = normalize_permissions(permissions)
    return bool(normalized.get(flag, False))