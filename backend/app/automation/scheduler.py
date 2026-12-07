from __future__ import annotations

import asyncio
from datetime import datetime, timedelta, timezone
from typing import Any

from sqlalchemy import select

from app.brain.service import SecondBrainService
from app.config import get_settings
from app.db.session import SessionLocal
from app.models.entities import Employee, SystemSetting, Task
from app.models.enums import TaskStatus
from app.models.phase4 import DailyReport, Notification, ScheduledJob
from app.security.emergency import get_emergency_stop
from app.services.logging import log_action
from app.websocket.hub import hub


def _parse_cron_next(cron_expr: str, after: datetime) -> datetime:
    """Sehr einfache cron-Unterstützung: 'M H * * *' oder Intervalle 'every:Nmin'."""
    expr = cron_expr.strip()
    if expr.startswith("every:"):
        raw = expr.split(":", 1)[1]
        if raw.endswith("min"):
            minutes = int(raw.replace("min", "") or "60")
            return after + timedelta(minutes=max(1, minutes))
        if raw.endswith("h"):
            hours = int(raw.replace("h", "") or "1")
            return after + timedelta(hours=max(1, hours))
        return after + timedelta(minutes=60)
    parts = expr.split()
    if len(parts) >= 2 and parts[0].isdigit() and parts[1].isdigit():
        minute, hour = int(parts[0]), int(parts[1])
        candidate = after.replace(hour=hour, minute=minute, second=0, microsecond=0)
        if candidate <= after:
            candidate += timedelta(days=1)
        return candidate
    return after + timedelta(hours=1)


class AutomationScheduler:
    def __init__(self) -> None:
        self._task: asyncio.Task[None] | None = None
        self._stop: asyncio.Event | None = None

    async def start(self) -> None:
        if self._task and not self._task.done():
            return
        self._stop = asyncio.Event()
        self._task = asyncio.create_task(self._loop(), name="automation-scheduler")

    async def stop(self) -> None:
        if self._stop:
            self._stop.set()
        if self._task:
            try:
                await asyncio.wait_for(self._task, timeout=2.0)
            except (asyncio.TimeoutError, RuntimeError):
                self._task.cancel()
            self._task = None
        self._stop = None

    def global_enabled(self, db) -> bool:  # noqa: ANN001
        row = db.get(SystemSetting, "automation_enabled")
        return True if row is None else bool(row.value)

    def _cost_guard_ok(self, db) -> bool:  # noqa: ANN001
        """Kosten-Schutz: stoppt Automatisierung bei erreichtem Tageslimit (echte API-Kosten)."""
        from sqlalchemy import func

        from app.models.entities import CostRecord

        settings = get_settings()
        start = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
        spent = (
            db.scalar(
                select(func.coalesce(func.sum(CostRecord.real_cost_usd), 0.0)).where(
                    CostRecord.created_at >= start
                )
            )
            or 0.0
        )
        limit_row = db.get(SystemSetting, "daily_cost_limit_usd")
        limit = float(limit_row.value) if limit_row else float(settings.daily_cost_limit_usd)
        return float(spent) < limit

    async def _loop(self) -> None:
        assert self._stop is not None
        while not self._stop.is_set():
            try:
                self._tick()
            except Exception:
                pass
            try:
                await asyncio.wait_for(self._stop.wait(), timeout=15.0)
            except asyncio.TimeoutError:
                continue

    def _tick(self) -> None:
        db = SessionLocal()
        try:
            if get_emergency_stop(db) or not self.global_enabled(db):
                return
            if not self._cost_guard_ok(db):
                return
            now = datetime.now(timezone.utc)
            jobs = db.scalars(
                select(ScheduledJob).where(
                    ScheduledJob.is_enabled.is_(True),
                    ScheduledJob.is_paused.is_(False),
                )
            ).all()
            # Loop-Schutz: max. 20 Jobs pro Tick
            ran = 0
            for job in jobs:
                if ran >= 20:
                    break
                if job.next_run_at is None:
                    job.next_run_at = _parse_cron_next(job.cron_expr, now)
                    db.commit()
                    continue
                if job.next_run_at > now:
                    continue
                # Loop-Schutz: max. 1 Lauf / Minute
                if job.last_run_at and (now - job.last_run_at).total_seconds() < 55:
                    continue
                try:
                    self._run_job(db, job)
                    job.last_error = None
                    job.run_count = int(job.run_count or 0) + 1
                    ran += 1
                except Exception as exc:  # noqa: BLE001
                    job.last_error = str(exc)
                job.last_run_at = now
                job.next_run_at = _parse_cron_next(job.cron_expr, now)
                db.commit()
        finally:
            db.close()

    def _run_job(self, db, job: ScheduledJob) -> None:  # noqa: ANN001
        if job.job_type == "daily_report":
            self._daily_report(db)
        elif job.job_type == "status_report":
            self._status_report(db, job)
        elif job.job_type == "task_check":
            self._task_check(db)
        else:
            self._status_report(db, job)
        log_action(
            db,
            action="automation.ran",
            actor_type="system",
            actor_id="scheduler",
            details={"job_id": job.id, "type": job.job_type},
        )
        hub.broadcast_sync({"type": "automation.ran", "payload": {"job_id": job.id}})

    def _notify(self, db, title: str, body: str, level: str = "info") -> None:  # noqa: ANN001
        db.add(Notification(level=level, title=title, body=body))
        db.commit()
        hub.broadcast_sync({"type": "notification.created", "payload": {"title": title, "level": level}})

    def _daily_report(self, db) -> None:  # noqa: ANN001
        today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        existing = db.scalar(select(DailyReport).where(DailyReport.report_date == today))
        open_tasks = db.scalar(select(Task).where(Task.status == TaskStatus.OFFEN).limit(1))
        employees = db.scalars(select(Employee).where(Employee.is_active.is_(True))).all()
        stats = {
            "active_employees": len(employees),
            "open_task_sample": bool(open_tasks),
            "generated_at": datetime.now(timezone.utc).isoformat(),
        }
        summary = (
            f"Tagesbericht {today}: {len(employees)} aktive Mitarbeiter. "
            "Automatisch erzeugt (ohne erfundene KI-Ergebnisse)."
        )
        if existing:
            existing.summary = summary
            existing.stats = stats
        else:
            db.add(DailyReport(report_date=today, summary=summary, stats=stats))
        SecondBrainService(db).capture(
            title=f"Tagesbericht {today}",
            body=summary,
            category="bericht",
            source_type="system",
            source_ref=f"daily:{today}",
            tags=["tagesbericht", "automatisierung"],
        )
        self._notify(db, "Tagesbericht", summary, "info")

    def _status_report(self, db, job: ScheduledJob) -> None:  # noqa: ANN001
        open_count = len(
            db.scalars(
                select(Task).where(
                    Task.status.in_(
                        [
                            TaskStatus.OFFEN,
                            TaskStatus.ZUGEWIESEN,
                            TaskStatus.IN_BEARBEITUNG,
                        ]
                    )
                )
            ).all()
        )
        body = f"Statusbericht: {open_count} offene/aktive Aufgaben."
        if job.employee_id:
            emp = db.get(Employee, job.employee_id)
            if emp:
                body = f"Status für {emp.first_name} {emp.last_name}: {body}"
        self._notify(db, "Statusbericht", body, "info")
        SecondBrainService(db).capture(
            title="Automatischer Statusbericht",
            body=body,
            category="bericht",
            source_type="system",
            source_ref=f"job:{job.id}",
            tags=["statusbericht"],
            employee_id=job.employee_id,
        )

    def _task_check(self, db) -> None:  # noqa: ANN001
        failed = db.scalars(select(Task).where(Task.status == TaskStatus.FEHLGESCHLAGEN)).all()
        if not failed:
            return
        body = f"{len(failed)} fehlgeschlagene Aufgaben geprüft."
        self._notify(db, "Aufgabenprüfung", body, "warning")
        for task in failed[:10]:
            SecondBrainService(db).capture(
                title=f"Fehler+Lösungshinweis: {task.title}",
                body=f"Aufgabe #{task.id} fehlgeschlagen. Zusammenfassung: {task.result_summary or '—'}",
                category="fehler",
                source_type="error_solution",
                source_ref=f"task:{task.id}",
                tags=["fehler", "aufgabe"],
            )


scheduler = AutomationScheduler()