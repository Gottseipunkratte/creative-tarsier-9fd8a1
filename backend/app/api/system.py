from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.entities import ActionLog, AgentJob, CostRecord, SystemSetting
from app.models.enums import JobStatus
from app.schemas.dtos import (
    ActionLogOut,
    CostRecordOut,
    EmergencyStopIn,
    EmergencyStopOut,
)
from app.security.emergency import get_emergency_stop, set_emergency_stop
from app.services.logging import log_action
from app.websocket.hub import hub

router = APIRouter()


@router.get("/emergency-stop", response_model=EmergencyStopOut)
def read_emergency_stop(db: Session = Depends(get_db)) -> EmergencyStopOut:
    return EmergencyStopOut(active=get_emergency_stop(db))


@router.post("/emergency-stop", response_model=EmergencyStopOut)
def write_emergency_stop(payload: EmergencyStopIn, db: Session = Depends(get_db)) -> EmergencyStopOut:
    active = set_emergency_stop(db, payload.active)
    if active:
        # Laufende Queue-Jobs abbrechen
        jobs = db.scalars(
            select(AgentJob).where(AgentJob.status.in_([JobStatus.QUEUED, JobStatus.RUNNING]))
        ).all()
        for job in jobs:
            if job.status == JobStatus.QUEUED:
                job.status = JobStatus.CANCELLED
                job.last_error = "Not-Aus aktiviert"
        db.commit()
    log_action(db, action="emergency_stop.changed", details={"active": active})
    hub.broadcast_sync({"type": "emergency_stop", "payload": {"active": active}})
    hub.broadcast_sync({"type": "dashboard.updated", "payload": {}})
    return EmergencyStopOut(active=active)


@router.get("/action-logs", response_model=list[ActionLogOut])
def list_action_logs(
    limit: int = Query(default=100, ge=1, le=500),
    db: Session = Depends(get_db),
) -> list[ActionLog]:
    return list(
        db.scalars(select(ActionLog).order_by(ActionLog.id.desc()).limit(limit)).all()
    )


@router.get("/costs", response_model=list[CostRecordOut])
def list_costs(
    limit: int = Query(default=100, ge=1, le=500),
    db: Session = Depends(get_db),
) -> list[CostRecord]:
    return list(
        db.scalars(select(CostRecord).order_by(CostRecord.id.desc()).limit(limit)).all()
    )


@router.get("/settings")
def get_settings_map(db: Session = Depends(get_db)) -> dict:
    rows = db.scalars(select(SystemSetting)).all()
    return {row.key: row.value for row in rows}


@router.put("/settings/{key}")
def put_setting(key: str, body: dict, db: Session = Depends(get_db)) -> dict:
    value = body.get("value")
    row = db.get(SystemSetting, key)
    if row is None:
        row = SystemSetting(key=key, value=value)
        db.add(row)
    else:
        row.value = value
    db.commit()
    log_action(db, action="setting.updated", details={"key": key})
    return {"key": key, "value": value}


@router.get("/auth")
def auth_status(db: Session = Depends(get_db)) -> dict:
    from app.security.auth import auth_enabled

    return {
        "enabled": auth_enabled(db),
        "header": "Authorization: Bearer <token> oder X-Firma-Token",
        "note": "Für Serverversion mit Browserzugriff; lokal standardmäßig aus",
    }


@router.post("/auth/enable")
def enable_auth(body: dict, db: Session = Depends(get_db)) -> dict:
    import hashlib
    import secrets

    enabled = bool(body.get("enabled", True))
    row = db.get(SystemSetting, "server_auth_enabled")
    if row is None:
        db.add(SystemSetting(key="server_auth_enabled", value=enabled))
    else:
        row.value = enabled
    plain = None
    if enabled:
        token = body.get("token") or secrets.token_urlsafe(24)
        plain = token
        token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()
        hash_row = db.get(SystemSetting, "server_auth_token_hash")
        if hash_row is None:
            db.add(SystemSetting(key="server_auth_token_hash", value=token_hash))
        else:
            hash_row.value = token_hash
    db.commit()
    log_action(db, action="auth.toggled", details={"enabled": enabled})
    result = {"enabled": enabled}
    if plain:
        result["token"] = plain
        result["warning"] = "Token nur einmalig angezeigt – sicher speichern"
    return result


@router.get("/version")
def server_version() -> dict:
    from app.db.session import database_backend

    return {
        "app": "Virtuelle KI-Firma",
        "phase": 5,
        "api": "1.5.0",
        "mode": "server-capable",
        "database": database_backend(),
        "multi_user": False,
        "multi_user_note": "Mehrbenutzer-RBAC entfällt bewusst; ein Geschäftsführer, optional Server-Auth-Token.",
    }


@router.get("/outbound")
def outbound_status(db: Session = Depends(get_db)) -> dict:
    from app.integrations.outbound import outbound_status as status

    return status(db)