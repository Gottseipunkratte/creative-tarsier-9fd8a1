from __future__ import annotations

from sqlalchemy.orm import Session

from app.models.entities import SystemSetting


EMERGENCY_KEY = "emergency_stop"


def get_emergency_stop(db: Session) -> bool:
    row = db.get(SystemSetting, EMERGENCY_KEY)
    if row is None:
        return False
    return bool(row.value)


def set_emergency_stop(db: Session, active: bool) -> bool:
    row = db.get(SystemSetting, EMERGENCY_KEY)
    if row is None:
        row = SystemSetting(key=EMERGENCY_KEY, value=active)
        db.add(row)
    else:
        row.value = active
    db.commit()
    return active