from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.automation.scheduler import _parse_cron_next, scheduler
from app.db.session import get_db
from app.models.entities import SystemSetting
from app.models.phase4 import DailyReport, ScheduledJob
from app.services.logging import log_action

router = APIRouter()


class JobIn(BaseModel):
    name: str
    job_type: str = "status_report"
    cron_expr: str = "every:60min"
    employee_id: Optional[int] = None
    task_id: Optional[int] = None
    payload: dict[str, Any] = Field(default_factory=dict)
    is_enabled: bool = True


class JobPatch(BaseModel):
    name: Optional[str] = None
    cron_expr: Optional[str] = None
    is_enabled: Optional[bool] = None
    is_paused: Optional[bool] = None
    payload: Optional[dict[str, Any]] = None


def _job_out(job: ScheduledJob) -> dict[str, Any]:
    return {
        "id": job.id,
        "name": job.name,
        "job_type": job.job_type,
        "cron_expr": job.cron_expr,
        "employee_id": job.employee_id,
        "task_id": job.task_id,
        "payload": job.payload or {},
        "is_enabled": job.is_enabled,
        "is_paused": job.is_paused,
        "last_run_at": job.last_run_at,
        "next_run_at": job.next_run_at,
        "run_count": job.run_count,
        "last_error": job.last_error,
        "created_at": job.created_at,
    }


@router.get("/enabled")
def automation_enabled(db: Session = Depends(get_db)) -> dict[str, bool]:
    return {"enabled": scheduler.global_enabled(db)}


@router.post("/enabled")
def set_automation_enabled(body: dict[str, bool], db: Session = Depends(get_db)) -> dict[str, bool]:
    enabled = bool(body.get("enabled", True))
    row = db.get(SystemSetting, "automation_enabled")
    if row is None:
        db.add(SystemSetting(key="automation_enabled", value=enabled))
    else:
        row.value = enabled
    db.commit()
    log_action(db, action="automation.global_toggled", details={"enabled": enabled})
    return {"enabled": enabled}


@router.get("/jobs")
def list_jobs(db: Session = Depends(get_db)) -> list[dict[str, Any]]:
    jobs = db.scalars(select(ScheduledJob).order_by(ScheduledJob.id.desc())).all()
    return [_job_out(j) for j in jobs]


@router.post("/jobs")
def create_job(payload: JobIn, db: Session = Depends(get_db)) -> dict[str, Any]:
    now = datetime.now(timezone.utc)
    job = ScheduledJob(
        **payload.model_dump(),
        next_run_at=_parse_cron_next(payload.cron_expr, now),
    )
    db.add(job)
    db.commit()
    db.refresh(job)
    log_action(db, action="automation.job_created", details={"id": job.id})
    return _job_out(job)


@router.patch("/jobs/{job_id}")
def patch_job(job_id: int, payload: JobPatch, db: Session = Depends(get_db)) -> dict[str, Any]:
    job = db.get(ScheduledJob, job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Job nicht gefunden")
    data = payload.model_dump(exclude_unset=True)
    for key, value in data.items():
        setattr(job, key, value)
    if "cron_expr" in data:
        job.next_run_at = _parse_cron_next(job.cron_expr, datetime.now(timezone.utc))
    db.commit()
    db.refresh(job)
    return _job_out(job)


@router.post("/jobs/{job_id}/pause")
def pause_job(job_id: int, db: Session = Depends(get_db)) -> dict[str, Any]:
    job = db.get(ScheduledJob, job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Job nicht gefunden")
    job.is_paused = True
    db.commit()
    db.refresh(job)
    return _job_out(job)


@router.post("/jobs/{job_id}/resume")
def resume_job(job_id: int, db: Session = Depends(get_db)) -> dict[str, Any]:
    job = db.get(ScheduledJob, job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Job nicht gefunden")
    job.is_paused = False
    job.next_run_at = _parse_cron_next(job.cron_expr, datetime.now(timezone.utc))
    db.commit()
    db.refresh(job)
    return _job_out(job)


@router.delete("/jobs/{job_id}")
def delete_job(job_id: int, db: Session = Depends(get_db)) -> dict[str, str]:
    job = db.get(ScheduledJob, job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Job nicht gefunden")
    job.is_enabled = False
    job.is_paused = True
    db.commit()
    log_action(db, action="automation.job_disabled", details={"id": job_id})
    return {"status": "deaktiviert"}


@router.get("/reports/daily")
def list_daily_reports(db: Session = Depends(get_db)) -> list[dict[str, Any]]:
    rows = db.scalars(select(DailyReport).order_by(DailyReport.id.desc()).limit(30)).all()
    return [
        {
            "id": r.id,
            "report_date": r.report_date,
            "summary": r.summary,
            "stats": r.stats or {},
            "created_at": r.created_at,
        }
        for r in rows
    ]


@router.post("/reports/daily/run")
def run_daily_now(db: Session = Depends(get_db)) -> dict[str, Any]:
    scheduler._daily_report(db)
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    row = db.scalar(select(DailyReport).where(DailyReport.report_date == today))
    return {
        "report_date": today,
        "summary": row.summary if row else "",
        "stats": row.stats if row else {},
    }
