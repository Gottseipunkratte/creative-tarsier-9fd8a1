from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.agents.runtime import runtime
from app.db.session import get_db
from app.models.entities import Employee, Task
from app.models.enums import ALLOWED_TASK_TRANSITIONS, TaskStatus
from app.providers.base import ProviderError
from app.schemas.dtos import TaskCreate, TaskOut, TaskUpdate
from app.services.logging import log_action
from app.websocket.hub import hub

router = APIRouter()


@router.get("", response_model=list[TaskOut])
def list_tasks(db: Session = Depends(get_db)) -> list[Task]:
    return list(db.scalars(select(Task).order_by(Task.updated_at.desc())).all())


@router.get("/statuses")
def list_statuses() -> list[dict[str, str]]:
    labels = {
        TaskStatus.OFFEN: "Offen",
        TaskStatus.GEPLANT: "Geplant",
        TaskStatus.ZUGEWIESEN: "Zugewiesen",
        TaskStatus.IN_BEARBEITUNG: "In Bearbeitung",
        TaskStatus.WARTET_AUF_RUECKMELDUNG: "Wartet auf Rückmeldung",
        TaskStatus.QUALITAETSKONTROLLE: "Qualitätskontrolle",
        TaskStatus.UEBERARBEITUNG: "Überarbeitung",
        TaskStatus.WARTET_AUF_FREIGABE: "Wartet auf Freigabe",
        TaskStatus.ABGESCHLOSSEN: "Abgeschlossen",
        TaskStatus.FEHLGESCHLAGEN: "Fehlgeschlagen",
    }
    return [{"value": s.value, "label": labels[s]} for s in TaskStatus]


@router.post("", response_model=TaskOut, status_code=201)
def create_task(payload: TaskCreate, db: Session = Depends(get_db)) -> Task:
    data = payload.model_dump(exclude={"start_work"})
    if data.get("assignee_id") is not None and db.get(Employee, data["assignee_id"]) is None:
        raise HTTPException(status_code=400, detail="Mitarbeiter nicht gefunden")
    task = Task(**data)
    if task.assignee_id and task.status == TaskStatus.OFFEN:
        task.status = TaskStatus.ZUGEWIESEN
    db.add(task)
    db.commit()
    db.refresh(task)
    log_action(db, action="task.created", details={"id": task.id, "title": task.title})
    hub.broadcast_sync({"type": "task.updated", "payload": {"task_id": task.id}})

    if payload.start_work:
        if not task.assignee_id:
            raise HTTPException(status_code=400, detail="Zum Starten muss ein Mitarbeiter zugewiesen sein")
        try:
            runtime.enqueue_task(db, task_id=task.id, employee_id=task.assignee_id)
        except ProviderError as exc:
            raise HTTPException(status_code=400, detail={"code": exc.code, "message": exc.message}) from exc
        db.refresh(task)
    return task


@router.get("/{task_id}", response_model=TaskOut)
def get_task(task_id: int, db: Session = Depends(get_db)) -> Task:
    task = db.get(Task, task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Aufgabe nicht gefunden")
    return task


@router.patch("/{task_id}", response_model=TaskOut)
def update_task(task_id: int, payload: TaskUpdate, db: Session = Depends(get_db)) -> Task:
    task = db.get(Task, task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Aufgabe nicht gefunden")

    data = payload.model_dump(exclude_unset=True, exclude={"start_work"})
    if "status" in data:
        new_status = TaskStatus(data["status"])
        current = TaskStatus(task.status)
        allowed = ALLOWED_TASK_TRANSITIONS.get(current, set())
        if new_status != current and new_status not in allowed:
            raise HTTPException(
                status_code=400,
                detail=f"Statuswechsel von {current.value} nach {new_status.value} nicht erlaubt",
            )
        if new_status == TaskStatus.ABGESCHLOSSEN:
            task.completed_at = datetime.now(timezone.utc)
        data["status"] = new_status.value

    if "assignee_id" in data and data["assignee_id"] is not None:
        if db.get(Employee, data["assignee_id"]) is None:
            raise HTTPException(status_code=400, detail="Mitarbeiter nicht gefunden")

    for key, value in data.items():
        setattr(task, key, value.value if hasattr(value, "value") else value)

    db.commit()
    db.refresh(task)
    log_action(db, action="task.updated", details={"id": task.id, "status": task.status})
    hub.broadcast_sync({"type": "task.updated", "payload": {"task_id": task.id}})

    if payload.start_work:
        if not task.assignee_id:
            raise HTTPException(status_code=400, detail="Zum Starten muss ein Mitarbeiter zugewiesen sein")
        try:
            runtime.enqueue_task(db, task_id=task.id, employee_id=task.assignee_id)
        except ProviderError as exc:
            raise HTTPException(status_code=400, detail={"code": exc.code, "message": exc.message}) from exc
        db.refresh(task)
    return task


@router.post("/{task_id}/start", response_model=TaskOut)
def start_task(task_id: int, db: Session = Depends(get_db)) -> Task:
    task = db.get(Task, task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Aufgabe nicht gefunden")
    if not task.assignee_id:
        raise HTTPException(status_code=400, detail="Kein Mitarbeiter zugewiesen")
    from app.projects.service import ProjectService

    blockers = ProjectService(db).blocking_dependencies(task_id)
    if blockers:
        titles = ", ".join(f"#{b.id} {b.title}" for b in blockers)
        raise HTTPException(
            status_code=400,
            detail={
                "code": "blocked_by_dependency",
                "message": f"Aufgabe blockiert durch: {titles}",
                "blockers": [{"id": b.id, "title": b.title} for b in blockers],
            },
        )
    try:
        runtime.enqueue_task(db, task_id=task.id, employee_id=task.assignee_id)
    except ProviderError as exc:
        raise HTTPException(status_code=400, detail={"code": exc.code, "message": exc.message}) from exc
    db.refresh(task)
    return task


@router.delete("/{task_id}", status_code=204)
def delete_task(task_id: int, db: Session = Depends(get_db)) -> None:
    task = db.get(Task, task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Aufgabe nicht gefunden")
    db.delete(task)
    db.commit()
    log_action(db, action="task.deleted", details={"id": task_id})
    hub.broadcast_sync({"type": "task.updated", "payload": {"task_id": task_id, "deleted": True}})