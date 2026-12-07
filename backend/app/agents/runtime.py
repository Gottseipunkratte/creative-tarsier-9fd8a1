from __future__ import annotations

import asyncio
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.db.session import SessionLocal
from app.models.entities import AgentJob, AiProvider, CostRecord, Employee, SystemSetting, Task
from app.models.enums import ActorType, JobStatus, TaskStatus, WorkStatus
from app.agents.tool_loop import run_agent_with_tools
from app.office.presence import sync_presence
from app.providers.base import ChatMessage, ProviderError
from app.providers.factory import build_provider
from app.sandbox.executor import workspace_root
from app.security.crypto import decrypt_secret
from app.security.emergency import get_emergency_stop
from app.services.logging import log_action
from app.websocket.hub import hub


class AgentRuntime:
    def __init__(self) -> None:
        self._task: asyncio.Task[None] | None = None
        self._stop: asyncio.Event | None = None
        self._semaphore: asyncio.Semaphore | None = None
        self._running_jobs: set[int] = set()
        self.session_factory = SessionLocal

    def configure(self, session_factory=SessionLocal) -> None:
        self.session_factory = session_factory

    async def start(self) -> None:
        if self._task and not self._task.done():
            return
        settings = get_settings()
        self._semaphore = asyncio.Semaphore(settings.max_parallel_requests)
        self._stop = asyncio.Event()
        self._task = asyncio.create_task(self._loop(), name="agent-runtime")

    async def stop(self) -> None:
        if self._stop is not None:
            self._stop.set()
        if self._task:
            try:
                await asyncio.wait_for(self._task, timeout=2.0)
            except (asyncio.TimeoutError, RuntimeError):
                self._task.cancel()
                try:
                    await self._task
                except (asyncio.CancelledError, RuntimeError):
                    pass
            self._task = None
        self._stop = None

    def enqueue_task(self, db: Session, *, task_id: int, employee_id: int) -> AgentJob | None:
        """Enqueue work if no active job exists for this task (loop protection)."""
        settings = get_settings()
        if get_emergency_stop(db):
            raise ProviderError(
                "emergency_stop",
                "Not-Aus aktiv: Es werden keine neuen KI-Jobs gestartet.",
            )

        employee = db.get(Employee, employee_id)
        if employee is None or not employee.is_active:
            raise ProviderError("employee_inactive", "Mitarbeiter ist nicht aktiv.")
        if employee.provider_id is None or not employee.model_name:
            raise ProviderError(
                "provider_not_configured",
                "Mitarbeiter hat keinen konfigurierten KI-Provider/Modell. "
                "Bitte unter Einstellungen einen Provider hinterlegen und dem Mitarbeiter zuweisen.",
            )
        provider = db.get(AiProvider, employee.provider_id)
        if provider is None or not provider.is_enabled:
            raise ProviderError(
                "provider_not_configured",
                "Kein aktiver KI-Provider für diesen Mitarbeiter. Bitte Provider aktivieren.",
            )

        existing = db.scalar(
            select(AgentJob).where(
                AgentJob.task_id == task_id,
                AgentJob.status.in_([JobStatus.QUEUED, JobStatus.RUNNING]),
            )
        )
        if existing is not None:
            return existing

        job = AgentJob(
            employee_id=employee_id,
            task_id=task_id,
            status=JobStatus.QUEUED,
            max_attempts=settings.max_job_attempts,
        )
        db.add(job)
        task = db.get(Task, task_id)
        if task is not None and task.status in {TaskStatus.OFFEN, TaskStatus.GEPLANT, TaskStatus.ZUGEWIESEN}:
            task.status = TaskStatus.ZUGEWIESEN
        db.commit()
        db.refresh(job)
        hub.broadcast_sync(
            {
                "type": "job.queued",
                "payload": {"job_id": job.id, "task_id": task_id, "employee_id": employee_id},
            }
        )
        return job

    async def _loop(self) -> None:
        assert self._stop is not None
        while not self._stop.is_set():
            try:
                await self._tick()
            except Exception:
                # Runtime darf nicht abstürzen
                pass
            try:
                await asyncio.wait_for(self._stop.wait(), timeout=0.5)
            except asyncio.TimeoutError:
                continue

    async def _tick(self) -> None:
        assert self._semaphore is not None
        db = self.session_factory()
        try:
            if get_emergency_stop(db):
                return
            if not self._within_limits(db):
                return

            jobs = db.scalars(
                select(AgentJob)
                .where(AgentJob.status == JobStatus.QUEUED)
                .order_by(AgentJob.id.asc())
                .limit(get_settings().max_parallel_requests)
            ).all()
            for job in jobs:
                if job.id in self._running_jobs:
                    continue
                if self._semaphore._value == 0:  # noqa: SLF001
                    break
                self._running_jobs.add(job.id)
                asyncio.create_task(self._run_job_guarded(job.id))
        finally:
            db.close()

    async def _run_job_guarded(self, job_id: int) -> None:
        assert self._semaphore is not None
        async with self._semaphore:
            try:
                await self._run_job(job_id)
            finally:
                self._running_jobs.discard(job_id)

    def _within_limits(self, db: Session) -> bool:
        settings = get_settings()
        start = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
        tokens = db.scalar(
            select(
                func.coalesce(func.sum(CostRecord.prompt_tokens + CostRecord.completion_tokens), 0)
            ).where(CostRecord.created_at >= start)
        ) or 0
        cost = db.scalar(
            select(func.coalesce(func.sum(CostRecord.real_cost_usd), 0.0)).where(
                CostRecord.created_at >= start
            )
        ) or 0.0
        token_limit = self._setting(db, "daily_token_limit", settings.daily_token_limit)
        cost_limit = self._setting(db, "daily_cost_limit_usd", settings.daily_cost_limit_usd)
        return int(tokens) < int(token_limit) and float(cost) < float(cost_limit)

    def _setting(self, db: Session, key: str, default: Any) -> Any:
        row = db.get(SystemSetting, key)
        return default if row is None else row.value

    async def _run_job(self, job_id: int) -> None:
        db = self.session_factory()
        try:
            job = db.get(AgentJob, job_id)
            if job is None or job.status != JobStatus.QUEUED:
                return
            if get_emergency_stop(db):
                job.status = JobStatus.CANCELLED
                job.last_error = "Not-Aus aktiv"
                job.finished_at = datetime.now(timezone.utc)
                db.commit()
                return

            employee = db.get(Employee, job.employee_id)
            task = db.get(Task, job.task_id)
            if employee is None or task is None:
                job.status = JobStatus.FAILED
                job.last_error = "Mitarbeiter oder Aufgabe fehlt"
                job.finished_at = datetime.now(timezone.utc)
                db.commit()
                return

            provider_row = db.get(AiProvider, employee.provider_id) if employee.provider_id else None
            if provider_row is None or not provider_row.is_enabled or not employee.model_name:
                job.status = JobStatus.FAILED
                job.last_error = "provider_not_configured"
                job.finished_at = datetime.now(timezone.utc)
                employee.work_status = WorkStatus.ERROR
                task.status = TaskStatus.FEHLGESCHLAGEN
                db.commit()
                hub.broadcast_sync(
                    {
                        "type": "job.failed",
                        "payload": {
                            "job_id": job.id,
                            "task_id": task.id,
                            "error": "provider_not_configured",
                        },
                    }
                )
                return

            api_key = None
            if provider_row.api_key_encrypted:
                api_key = decrypt_secret(provider_row.api_key_encrypted)

            provider = build_provider(
                provider_row.provider_type,
                api_key=api_key,
                base_url=provider_row.base_url,
                settings=provider_row.settings or {},
            )

            job.status = JobStatus.RUNNING
            job.attempts += 1
            job.started_at = datetime.now(timezone.utc)
            employee.work_status = WorkStatus.WORKING
            task.status = TaskStatus.IN_BEARBEITUNG
            sync_presence(db, employee.id, employee.work_status)
            db.commit()
            hub.broadcast_sync(
                {
                    "type": "job.running",
                    "payload": {
                        "job_id": job.id,
                        "task_id": task.id,
                        "employee_id": employee.id,
                    },
                }
            )
            hub.broadcast_sync(
                {
                    "type": "employee.status",
                    "payload": {"employee_id": employee.id, "work_status": employee.work_status},
                }
            )

            workspace_root(employee.id)
            system_prompt = employee.system_prompt or (
                f"Du bist {employee.first_name} {employee.last_name}, "
                f"Position: {employee.position}. Persönlichkeit: {employee.personality}. "
                "Arbeite präzise und auf Deutsch."
            )
            messages = [
                ChatMessage(role="system", content=system_prompt),
                ChatMessage(
                    role="user",
                    content=(
                        f"Aufgabe #{task.id}: {task.title}\n\n"
                        f"{task.description}\n\n"
                        "Nutze verfügbare Werkzeuge für echte Dateien/Ergebnisse. "
                        "Erfinde keine Tools und keine Ergebnisse."
                    ),
                ),
            ]

            try:
                result, tool_trace = await run_agent_with_tools(
                    db,
                    provider=provider,
                    employee=employee,
                    task=task,
                    model=employee.model_name,
                    messages=messages,
                    job_id=job.id,
                )
            except ProviderError as exc:
                await self._fail_or_retry(db, job, employee, task, f"{exc.code}: {exc.message}")
                return
            except Exception as exc:  # noqa: BLE001
                await self._fail_or_retry(db, job, employee, task, str(exc))
                return

            virtual_cost = float((employee.virtual_salary or 0) / 160.0)
            cost = CostRecord(
                employee_id=employee.id,
                task_id=task.id,
                provider_id=provider_row.id,
                model_name=result.model or employee.model_name,
                prompt_tokens=result.prompt_tokens,
                completion_tokens=result.completion_tokens,
                real_cost_usd=float(result.real_cost_usd),
                virtual_cost=virtual_cost,
            )
            db.add(cost)

            awaiting_approval = any(
                (item.get("result") or {}).get("requires_approval") for item in tool_trace
            )
            job.result = {"content": result.content, "tools": tool_trace}
            job.finished_at = datetime.now(timezone.utc)
            job.last_error = None
            task.result_summary = result.content
            last_tool = None
            if tool_trace:
                last_tool = str(tool_trace[-1].get("tool") or "")
            if awaiting_approval:
                job.status = JobStatus.COMPLETED
                task.status = TaskStatus.WARTET_AUF_RUECKMELDUNG
                employee.work_status = WorkStatus.WAITING
            else:
                job.status = JobStatus.COMPLETED
                task.status = TaskStatus.WARTET_AUF_FREIGABE
                employee.work_status = WorkStatus.IDLE
            sync_presence(db, employee.id, employee.work_status, last_tool=last_tool)
            memory = list(employee.memory or [])
            memory.append(
                {
                    "task_id": task.id,
                    "summary": result.content[:500],
                    "tools": [t.get("tool") for t in tool_trace],
                    "at": datetime.now(timezone.utc).isoformat(),
                }
            )
            employee.memory = memory[-50:]
            db.commit()

            log_action(
                db,
                action="job.completed",
                actor_type=ActorType.EMPLOYEE,
                actor_id=str(employee.id),
                details={"job_id": job.id, "task_id": task.id, "tools": len(tool_trace)},
            )
            hub.broadcast_sync(
                {
                    "type": "job.completed",
                    "payload": {"job_id": job.id, "task_id": task.id, "employee_id": employee.id},
                }
            )
            hub.broadcast_sync(
                {
                    "type": "cost.recorded",
                    "payload": {
                        "real_cost_usd": cost.real_cost_usd,
                        "virtual_cost": cost.virtual_cost,
                        "tokens": cost.prompt_tokens + cost.completion_tokens,
                    },
                }
            )
            hub.broadcast_sync({"type": "task.updated", "payload": {"task_id": task.id}})
            hub.broadcast_sync({"type": "dashboard.updated", "payload": {}})
        finally:
            db.close()

    async def _fail_or_retry(
        self,
        db: Session,
        job: AgentJob,
        employee: Employee,
        task: Task,
        error: str,
    ) -> None:
        job.last_error = error
        if job.attempts < job.max_attempts and "provider_not_configured" not in error:
            job.status = JobStatus.QUEUED
            employee.work_status = WorkStatus.WAITING
            db.commit()
            hub.broadcast_sync(
                {
                    "type": "job.queued",
                    "payload": {"job_id": job.id, "task_id": task.id, "retry": True, "error": error},
                }
            )
            return

        job.status = JobStatus.FAILED
        job.finished_at = datetime.now(timezone.utc)
        employee.work_status = WorkStatus.ERROR
        task.status = TaskStatus.FEHLGESCHLAGEN
        db.commit()
        log_action(
            db,
            action="job.failed",
            actor_type=ActorType.SYSTEM,
            actor_id="runtime",
            details={"job_id": job.id, "task_id": task.id, "error": error},
        )
        try:
            from app.brain.service import SecondBrainService

            SecondBrainService(db).capture(
                title=f"Fehler+Lösung: Aufgabe #{task.id}",
                body=(
                    f"Fehler: {error}\n"
                    f"Aufgabe: {task.title}\n"
                    f"Zusammenfassung: {task.result_summary or '—'}\n"
                    "Hinweis: Provider/Logs prüfen, Limits und Tools kontrollieren."
                ),
                category="fehler",
                source_type="error_solution",
                source_ref=f"task:{task.id}",
                tags=["fehler", "lösung"],
                employee_id=employee.id,
            )
        except Exception:
            pass
        hub.broadcast_sync(
            {
                "type": "job.failed",
                "payload": {"job_id": job.id, "task_id": task.id, "error": error},
            }
        )


runtime = AgentRuntime()