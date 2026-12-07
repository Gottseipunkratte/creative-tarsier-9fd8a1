from __future__ import annotations

from datetime import datetime
from typing import Any, Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.projects.service import ProjectError, ProjectService

router = APIRouter()


class ProjectIn(BaseModel):
    name: str
    description: str = ""
    owner_employee_id: Optional[int] = None


class ProjectPatch(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    status: Optional[str] = None
    deadline: Optional[datetime] = None
    owner_employee_id: Optional[int] = None
    tags: Optional[list[str]] = None


class MilestoneIn(BaseModel):
    title: str
    description: str = ""
    due_at: Optional[datetime] = None


class DependencyIn(BaseModel):
    task_id: int
    depends_on_task_id: int


class IssueIn(BaseModel):
    title: str
    body: str = ""
    severity: str = "medium"
    task_id: Optional[int] = None


@router.get("")
def list_projects(db: Session = Depends(get_db)) -> list[dict[str, Any]]:
    rows = ProjectService(db).list_projects()
    return [
        {
            "id": p.id,
            "name": p.name,
            "description": p.description,
            "status": p.status,
            "progress_percent": p.progress_percent,
            "deadline": p.deadline,
        }
        for p in rows
    ]


@router.post("")
def create_project(payload: ProjectIn, db: Session = Depends(get_db)) -> dict[str, Any]:
    p = ProjectService(db).create(**payload.model_dump())
    return {"id": p.id, "name": p.name, "status": p.status}


@router.post("/dependencies")
def add_dependency(payload: DependencyIn, db: Session = Depends(get_db)) -> dict[str, Any]:
    try:
        d = ProjectService(db).set_dependency(payload.task_id, payload.depends_on_task_id)
    except ProjectError as exc:
        raise HTTPException(status_code=400, detail={"code": exc.code, "message": exc.message}) from exc
    return {"id": d.id, "task_id": d.task_id, "depends_on_task_id": d.depends_on_task_id}


@router.get("/tasks/{task_id}/blockers")
def task_blockers(task_id: int, db: Session = Depends(get_db)) -> dict[str, Any]:
    blockers = ProjectService(db).blocking_dependencies(task_id)
    return {
        "task_id": task_id,
        "blocked": len(blockers) > 0,
        "blockers": [{"id": t.id, "title": t.title, "status": t.status} for t in blockers],
    }


@router.get("/{project_id}")
def get_project(project_id: int, db: Session = Depends(get_db)) -> dict[str, Any]:
    try:
        return ProjectService(db).detail(project_id)
    except ProjectError as exc:
        raise HTTPException(status_code=404, detail=exc.message) from exc


@router.patch("/{project_id}")
def patch_project(project_id: int, payload: ProjectPatch, db: Session = Depends(get_db)) -> dict[str, Any]:
    try:
        p = ProjectService(db).update(project_id, **payload.model_dump(exclude_unset=True))
    except ProjectError as exc:
        raise HTTPException(status_code=404, detail=exc.message) from exc
    return {"id": p.id, "name": p.name, "progress_percent": p.progress_percent, "status": p.status}


@router.post("/{project_id}/milestones")
def add_milestone(project_id: int, payload: MilestoneIn, db: Session = Depends(get_db)) -> dict[str, Any]:
    try:
        m = ProjectService(db).add_milestone(project_id, **payload.model_dump())
    except ProjectError as exc:
        raise HTTPException(status_code=404, detail=exc.message) from exc
    return {"id": m.id, "title": m.title, "is_done": m.is_done}


@router.post("/{project_id}/issues")
def add_issue(project_id: int, payload: IssueIn, db: Session = Depends(get_db)) -> dict[str, Any]:
    try:
        issue = ProjectService(db).add_issue(project_id, **payload.model_dump())
    except ProjectError as exc:
        raise HTTPException(status_code=404, detail=exc.message) from exc
    return {"id": issue.id, "title": issue.title, "status": issue.status}


@router.post("/{project_id}/status-report")
def status_report(project_id: int, db: Session = Depends(get_db)) -> dict[str, Any]:
    try:
        return ProjectService(db).status_report(project_id)
    except ProjectError as exc:
        raise HTTPException(status_code=404, detail=exc.message) from exc


@router.get("/{project_id}/files")
def project_files(project_id: int, db: Session = Depends(get_db)) -> dict[str, Any]:
    try:
        ProjectService(db).get(project_id)
    except ProjectError as exc:
        raise HTTPException(status_code=404, detail=exc.message) from exc
    return {"project_id": project_id, "files": ProjectService(db).list_files(project_id)}
