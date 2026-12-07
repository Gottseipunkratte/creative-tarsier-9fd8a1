from datetime import datetime, timezone

import psutil
from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.entities import AgentJob, AiProvider, CostRecord, Employee, Task
from app.models.enums import JobStatus, TaskStatus, WorkStatus
from app.schemas.dtos import DashboardOut
from app.security.emergency import get_emergency_stop

router = APIRouter()


@router.get("", response_model=DashboardOut)
def get_dashboard(db: Session = Depends(get_db)) -> DashboardOut:
    start = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
    employee_count = db.scalar(select(func.count(Employee.id))) or 0
    active_employees = db.scalar(select(func.count(Employee.id)).where(Employee.is_active.is_(True))) or 0
    working_employees = (
        db.scalar(select(func.count(Employee.id)).where(Employee.work_status == WorkStatus.WORKING)) or 0
    )
    open_statuses = [
        TaskStatus.OFFEN,
        TaskStatus.GEPLANT,
        TaskStatus.ZUGEWIESEN,
        TaskStatus.IN_BEARBEITUNG,
        TaskStatus.WARTET_AUF_RUECKMELDUNG,
        TaskStatus.QUALITAETSKONTROLLE,
        TaskStatus.UEBERARBEITUNG,
        TaskStatus.WARTET_AUF_FREIGABE,
    ]
    open_tasks = db.scalar(select(func.count(Task.id)).where(Task.status.in_(open_statuses))) or 0
    completed_tasks = (
        db.scalar(select(func.count(Task.id)).where(Task.status == TaskStatus.ABGESCHLOSSEN)) or 0
    )
    failed_tasks = (
        db.scalar(select(func.count(Task.id)).where(Task.status == TaskStatus.FEHLGESCHLAGEN)) or 0
    )
    queued_jobs = db.scalar(select(func.count(AgentJob.id)).where(AgentJob.status == JobStatus.QUEUED)) or 0
    running_jobs = (
        db.scalar(select(func.count(AgentJob.id)).where(AgentJob.status == JobStatus.RUNNING)) or 0
    )
    real_cost = (
        db.scalar(
            select(func.coalesce(func.sum(CostRecord.real_cost_usd), 0.0)).where(
                CostRecord.created_at >= start
            )
        )
        or 0.0
    )
    virtual_cost = (
        db.scalar(
            select(func.coalesce(func.sum(CostRecord.virtual_cost), 0.0)).where(
                CostRecord.created_at >= start
            )
        )
        or 0.0
    )
    tokens = (
        db.scalar(
            select(
                func.coalesce(func.sum(CostRecord.prompt_tokens + CostRecord.completion_tokens), 0)
            ).where(CostRecord.created_at >= start)
        )
        or 0
    )
    providers_configured = db.scalar(select(func.count(AiProvider.id))) or 0
    providers_enabled = (
        db.scalar(select(func.count(AiProvider.id)).where(AiProvider.is_enabled.is_(True))) or 0
    )

    vm = psutil.virtual_memory()
    disk = psutil.disk_usage("/")
    system_resources = {
        "cpu_percent": psutil.cpu_percent(interval=0.0),
        "ram_percent": vm.percent,
        "ram_used_gb": round(vm.used / (1024**3), 2),
        "ram_total_gb": round(vm.total / (1024**3), 2),
        "disk_percent": disk.percent,
        "disk_free_gb": round(disk.free / (1024**3), 2),
    }

    return DashboardOut(
        employee_count=int(employee_count),
        active_employees=int(active_employees),
        working_employees=int(working_employees),
        open_tasks=int(open_tasks),
        completed_tasks=int(completed_tasks),
        failed_tasks=int(failed_tasks),
        queued_jobs=int(queued_jobs),
        running_jobs=int(running_jobs),
        real_cost_usd_today=float(real_cost),
        virtual_cost_today=float(virtual_cost),
        tokens_today=int(tokens),
        emergency_stop=get_emergency_stop(db),
        providers_configured=int(providers_configured),
        providers_enabled=int(providers_enabled),
        system_resources=system_resources,
    )