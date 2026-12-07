from __future__ import annotations

import json
import shutil
import sqlite3
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from app.config import get_settings
from app.services.logging import log_action


class BackupError(Exception):
    def __init__(self, code: str, message: str) -> None:
        self.code = code
        self.message = message
        super().__init__(message)


def backup_dir() -> Path:
    settings = get_settings()
    # Optional externes Zielverzeichnis (Setting oder Config)
    target = settings.backup_target_dir
    try:
        from app.db.session import SessionLocal
        from app.models.entities import SystemSetting

        with SessionLocal() as db:
            row = db.get(SystemSetting, "backup_target_dir")
            if row and row.value:
                target = str(row.value)
    except Exception:
        pass
    path = Path(target) if target else (settings.data_dir / "backups")
    path.mkdir(parents=True, exist_ok=True)
    return path


def _retention_count(db=None) -> int:  # noqa: ANN001
    settings = get_settings()
    if db is not None:
        from app.models.entities import SystemSetting

        row = db.get(SystemSetting, "backup_retention_count")
        if row is not None:
            try:
                return max(1, int(row.value))
            except Exception:
                pass
    return max(1, int(settings.backup_retention_count or 14))


def apply_retention(*, db=None) -> list[str]:  # noqa: ANN001
    keep = _retention_count(db)
    files = sorted(backup_dir().glob("backup_*.zip"), key=lambda p: p.stat().st_mtime, reverse=True)
    deleted: list[str] = []
    for path in files[keep:]:
        path.unlink(missing_ok=True)
        deleted.append(path.name)
    return deleted


def _db_path() -> Path:
    settings = get_settings()
    url = settings.resolved_database_url()
    if url.startswith("sqlite:///"):
        return Path(url.replace("sqlite:///", "", 1))
    raise BackupError(
        "unsupported_db",
        "Datei-Backup unterstützt SQLite. Bei PostgreSQL bitte pg_dump nutzen "
        "(DATABASE_URL=postgresql+psycopg://...).",
    )


def create_backup(*, label: str | None = None, db=None) -> dict[str, Any]:  # noqa: ANN001
    settings = get_settings()
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    name = f"backup_{stamp}"
    if label:
        safe = "".join(c if c.isalnum() or c in "-_" else "_" for c in label)[:40]
        name = f"{name}_{safe}"
    archive = backup_dir() / f"{name}.zip"
    db_path = _db_path()
    if not db_path.exists():
        raise BackupError("no_database", f"Datenbank nicht gefunden: {db_path}")

    dump_path = backup_dir() / f"{name}.db"
    src = sqlite3.connect(str(db_path))
    try:
        dst = sqlite3.connect(str(dump_path))
        try:
            src.backup(dst)
        finally:
            dst.close()
    finally:
        src.close()

    meta = {
        "created_at": datetime.now(timezone.utc).isoformat(),
        "label": label,
        "app": settings.app_name,
        "includes": ["firma.db", "workspaces", "projects", "voice", "avatars"],
        "target_dir": str(backup_dir()),
    }
    with zipfile.ZipFile(archive, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.write(dump_path, arcname="firma.db")
        zf.writestr("manifest.json", json.dumps(meta, ensure_ascii=False, indent=2))
        for folder_name in ("workspaces", "projects", "voice", "avatars"):
            folder = settings.data_dir / folder_name
            if not folder.exists():
                continue
            for path in folder.rglob("*"):
                if path.is_file():
                    zf.write(path, arcname=f"{folder_name}/{path.relative_to(folder).as_posix()}")
    dump_path.unlink(missing_ok=True)

    deleted = apply_retention(db=db)

    if db is not None:
        log_action(
            db,
            action="backup.created",
            details={"path": str(archive), "label": label, "retention_deleted": deleted},
        )

    return {
        "filename": archive.name,
        "path": str(archive),
        "size_bytes": archive.stat().st_size,
        "created_at": meta["created_at"],
        "manifest": meta,
        "retention_deleted": deleted,
        "target_dir": str(backup_dir()),
    }


def list_backups() -> list[dict[str, Any]]:
    items = []
    for path in sorted(backup_dir().glob("backup_*.zip"), reverse=True):
        items.append(
            {
                "filename": path.name,
                "path": str(path),
                "size_bytes": path.stat().st_size,
                "modified_at": datetime.fromtimestamp(path.stat().st_mtime, tz=timezone.utc).isoformat(),
            }
        )
    return items


def restore_backup(filename: str, *, db=None) -> dict[str, Any]:  # noqa: ANN001
    settings = get_settings()
    archive = backup_dir() / Path(filename).name
    if not archive.is_file():
        raise BackupError("not_found", "Backup-Datei nicht gefunden")

    db_path = _db_path()
    extract_root = backup_dir() / "_restore_tmp"
    if extract_root.exists():
        shutil.rmtree(extract_root)
    extract_root.mkdir(parents=True)

    with zipfile.ZipFile(archive, "r") as zf:
        zf.extractall(extract_root)

    restored_db = extract_root / "firma.db"
    if not restored_db.is_file():
        raise BackupError("invalid_backup", "Backup enthält keine firma.db")

    if db_path.exists():
        safety = backup_dir() / f"pre_restore_{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}.db"
        shutil.copy2(db_path, safety)

    shutil.copy2(restored_db, db_path)

    for folder_name in ("workspaces", "projects", "voice", "avatars"):
        src = extract_root / folder_name
        dst = settings.data_dir / folder_name
        if src.exists():
            if dst.exists():
                shutil.rmtree(dst)
            shutil.copytree(src, dst)

    shutil.rmtree(extract_root, ignore_errors=True)

    if db is not None:
        log_action(db, action="backup.restored", details={"filename": archive.name})

    return {
        "restored": archive.name,
        "database": str(db_path),
        "note": "Wiederherstellung abgeschlossen – Backend ggf. neu starten",
    }


def maybe_auto_backup(db=None) -> dict[str, Any] | None:  # noqa: ANN001
    from app.models.entities import SystemSetting

    if db is None:
        return None
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    row = db.get(SystemSetting, "last_auto_backup_date")
    if row is not None and str(row.value) == today:
        return None
    enabled = db.get(SystemSetting, "auto_backup_enabled")
    if enabled is not None and not bool(enabled.value):
        return None
    result = create_backup(label="auto", db=db)
    if row is None:
        db.add(SystemSetting(key="last_auto_backup_date", value=today))
    else:
        row.value = today
    db.commit()
    return result
