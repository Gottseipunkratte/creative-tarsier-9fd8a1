#!/usr/bin/env python3
"""CLI für Backup und Wiederherstellung der Virtuellen KI-Firma."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from app.backup.service import BackupError, create_backup, list_backups, restore_backup  # noqa: E402
from app.db.session import SessionLocal, init_db  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description="Backup / Restore")
    sub = parser.add_subparsers(dest="cmd", required=True)

    create_p = sub.add_parser("create", help="Backup erzeugen")
    create_p.add_argument("--label", default=None)

    sub.add_parser("list", help="Backups auflisten")

    restore_p = sub.add_parser("restore", help="Backup wiederherstellen")
    restore_p.add_argument("filename", help="Dateiname unter data/backups/")

    args = parser.parse_args()
    init_db()
    db = SessionLocal()
    try:
        if args.cmd == "create":
            result = create_backup(label=args.label, db=db)
            print(json.dumps(result, ensure_ascii=False, indent=2))
            return 0
        if args.cmd == "list":
            print(json.dumps(list_backups(), ensure_ascii=False, indent=2))
            return 0
        if args.cmd == "restore":
            result = restore_backup(args.filename, db=db)
            print(json.dumps(result, ensure_ascii=False, indent=2))
            return 0
    except BackupError as exc:
        print(json.dumps({"error": exc.code, "message": exc.message}, ensure_ascii=False), file=sys.stderr)
        return 1
    finally:
        db.close()
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
