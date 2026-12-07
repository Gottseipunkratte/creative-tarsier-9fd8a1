from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.models.entities import Department, SystemSetting
from app.office.seed import seed_office


DEFAULT_DEPARTMENTS = [
    ("Geschäftsassistenz", "Aufgaben organisieren, Aufträge verteilen, Projekte überwachen."),
    ("IT/Softwareentwicklung", "Programme, Webseiten, Tests, Git, Server und technische Doku."),
    ("Marketing/Design", "Kampagnen, Texte, Webdesign, Produktideen und Grafiken."),
    ("Forschung", "Recherchen, Quellenprüfung, Technologievergleiche und Analysen."),
    ("Personal", "Virtuelle Mitarbeiter erstellen, bewerten und Schulungen verwalten."),
    ("Buchhaltung", "Virtuelle Gehälter, Budget und echte KI-API-Kosten erfassen."),
    ("Qualitätsmanagement", "Ergebnisse prüfen, Fehler finden und Überarbeitung anstoßen."),
]


def seed_defaults(db: Session) -> None:
    settings = get_settings()
    defaults = {
        "emergency_stop": False,
        "max_parallel_requests": settings.max_parallel_requests,
        "daily_token_limit": settings.daily_token_limit,
        "daily_cost_limit_usd": settings.daily_cost_limit_usd,
        "virtual_economy_enabled": False,
        "automation_enabled": True,
        "server_auth_enabled": False,
        "economy_start_capital": 100_000.0,
        "economy_company_level": 1,
        "economy_satisfaction": 0.75,
        "auto_backup_enabled": True,
        "backup_retention_count": 14,
        "backup_target_dir": "",
        "outbound_webhook_mode": "target",
    }
    for key, value in defaults.items():
        if db.get(SystemSetting, key) is None:
            db.add(SystemSetting(key=key, value=value))

    for name, description in DEFAULT_DEPARTMENTS:
        exists = db.scalar(select(Department).where(Department.name == name))
        if exists is None:
            db.add(Department(name=name, description=description))
    db.commit()
    seed_office(db)
    _seed_default_jobs(db)


def _seed_default_jobs(db: Session) -> None:
    from datetime import datetime, timezone

    from app.automation.scheduler import _parse_cron_next
    from app.models.phase4 import ScheduledJob

    defaults = [
        ("Täglicher Statusbericht", "status_report", "0 18 * * *"),
        ("Tagesbericht", "daily_report", "0 20 * * *"),
        ("Aufgabenprüfung", "task_check", "every:60min"),
    ]
    now = datetime.now(timezone.utc)
    for name, job_type, cron in defaults:
        exists = db.scalar(select(ScheduledJob).where(ScheduledJob.name == name))
        if exists is None:
            db.add(
                ScheduledJob(
                    name=name,
                    job_type=job_type,
                    cron_expr=cron,
                    next_run_at=_parse_cron_next(cron, now),
                    is_enabled=True,
                )
            )
    db.commit()