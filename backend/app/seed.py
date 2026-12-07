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