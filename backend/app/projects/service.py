from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.models.entities import Task
from app.models.enums import TaskStatus
from app.models.projects import Milestone, Project, ProjectChange, ProjectIssue, TaskDependency
from app.sandbox.executor import project_root
from app.services.logging import log_action
from app.websocket.hub import hub


TERMINAL_DONE = {TaskStatus.ABGESCHLOSSEN}


class ProjectError(Exception):
    def __init__(self, code: str, message: str) -> None:
        self.code = code
        self.message = message
        super().__init__(message)


class ProjectService:
    def __init__(self, db: Session) -> None:
        self.db = db

    def _log_change(
        self,
        project_id: int,
        *,
        change_type: str,
        summary: str,
        details: dict[str, Any] | None = None,
        actor: str = "ceo",
    ) -> None:
        self.db.add(
            ProjectChange(
                project_id=project_id,
                actor=actor,
                change_type=change_type,
                summary=summary,
                details=details or {},
            )
        )

    def create(self, *, name: str, description: str = "", owner_employee_id: int | None = None) -> Project:
        project = Project(
            name=name,
            description=description,
            owner_employee_id=owner_employee_id,
        )
        self.db.add(project)
        self.db.commit()
        self.db.refresh(project)
        project_root(project.id)
        self._log_change(project.id, change_type="created", summary=f"Projekt „{name}“ angelegt")
        self.db.commit()
        log_action(self.db, action="project.created", details={"id": project.id})
        hub.broadcast_sync({"type": "project.updated", "payload": {"project_id": project.id}})
        return project

    def list_projects(self) -> list[Project]:
        return list(self.db.scalars(select(Project).order_by(Project.id.desc())).all())

    def get(self, project_id: int) -> Project:
        project = self.db.get(Project, project_id)
        if project is None:
            raise ProjectError("not_found", "Projekt nicht gefunden")
        return project

    def update(self, project_id: int, **fields: Any) -> Project:
        project = self.get(project_id)
        for key, value in fields.items():
            if value is not None and hasattr(project, key):
                setattr(project, key, value)
        self._log_change(project_id, change_type="update", summary="Projekt aktualisiert", details=fields)
        self.db.commit()
        self.db.refresh(project)
        hub.broadcast_sync({"type": "project.updated", "payload": {"project_id": project.id}})
        return project

    def add_milestone(
        self,
        project_id: int,
        *,
        title: str,
        description: str = "",
        due_at: datetime | None = None,
    ) -> Milestone:
        self.get(project_id)
        ms = Milestone(project_id=project_id, title=title, description=description, due_at=due_at)
        self.db.add(ms)
        self._log_change(project_id, change_type="milestone", summary=f"Meilenstein: {title}")
        self.db.commit()
        self.db.refresh(ms)
        return ms

    def set_dependency(self, task_id: int, depends_on_task_id: int) -> TaskDependency:
        if task_id == depends_on_task_id:
            raise ProjectError("invalid_dependency", "Aufgabe kann nicht von sich selbst abhängen")
        task = self.db.get(Task, task_id)
        blocker = self.db.get(Task, depends_on_task_id)
        if task is None or blocker is None:
            raise ProjectError("not_found", "Aufgabe nicht gefunden")
        existing = self.db.scalar(
            select(TaskDependency).where(
                TaskDependency.task_id == task_id,
                TaskDependency.depends_on_task_id == depends_on_task_id,
            )
        )
        if existing:
            return existing
        dep = TaskDependency(task_id=task_id, depends_on_task_id=depends_on_task_id)
        self.db.add(dep)
        if task.project_id:
            self._log_change(
                task.project_id,
                change_type="dependency",
                summary=f"Abhängigkeit: #{task_id} wartet auf #{depends_on_task_id}",
            )
        self.db.commit()
        self.db.refresh(dep)
        return dep

    def blocking_dependencies(self, task_id: int) -> list[Task]:
        deps = self.db.scalars(
            select(TaskDependency).where(TaskDependency.task_id == task_id)
        ).all()
        blockers: list[Task] = []
        for dep in deps:
            other = self.db.get(Task, dep.depends_on_task_id)
            if other and other.status != TaskStatus.ABGESCHLOSSEN:
                blockers.append(other)
        return blockers

    def recompute_progress(self, project_id: int) -> Project:
        project = self.get(project_id)
        tasks = self.db.scalars(select(Task).where(Task.project_id == project_id)).all()
        if not tasks:
            project.progress_percent = 0.0
        else:
            done = sum(1 for t in tasks if t.status == TaskStatus.ABGESCHLOSSEN)
            project.progress_percent = round(100.0 * done / len(tasks), 1)
        self.db.commit()
        self.db.refresh(project)
        return project

    def add_issue(
        self,
        project_id: int,
        *,
        title: str,
        body: str = "",
        severity: str = "medium",
        task_id: int | None = None,
    ) -> ProjectIssue:
        self.get(project_id)
        issue = ProjectIssue(
            project_id=project_id,
            title=title,
            body=body,
            severity=severity,
            task_id=task_id,
        )
        self.db.add(issue)
        self._log_change(project_id, change_type="issue", summary=f"Fehlerbericht: {title}")
        self.db.commit()
        self.db.refresh(issue)
        return issue

    def status_report(self, project_id: int) -> dict[str, Any]:
        project = self.recompute_progress(project_id)
        tasks = self.db.scalars(select(Task).where(Task.project_id == project_id)).all()
        open_count = sum(1 for t in tasks if t.status != TaskStatus.ABGESCHLOSSEN)
        failed = sum(1 for t in tasks if t.status == TaskStatus.FEHLGESCHLAGEN)
        milestones = self.db.scalars(
            select(Milestone).where(Milestone.project_id == project_id)
        ).all()
        issues_open = self.db.scalar(
            select(func.count(ProjectIssue.id)).where(
                ProjectIssue.project_id == project_id,
                ProjectIssue.status == "offen",
            )
        ) or 0
        summary = (
            f"Statusbericht „{project.name}“: Fortschritt {project.progress_percent}% · "
            f"{open_count} offene / {failed} fehlgeschlagene Aufgaben · "
            f"{sum(1 for m in milestones if m.is_done)}/{len(milestones)} Meilensteine · "
            f"{issues_open} offene Fehlerberichte."
        )
        self._log_change(project_id, change_type="status_report", summary=summary)
        self.db.commit()
        from app.brain.service import SecondBrainService

        SecondBrainService(self.db).capture(
            title=f"Projektstatus: {project.name}",
            body=summary,
            category="bericht",
            source_type="system",
            source_ref=f"project:{project_id}",
            tags=["projekt", "statusbericht"],
        )
        from app.models.phase4 import Notification

        self.db.add(Notification(level="info", title=f"Projektstatus {project.name}", body=summary))
        self.db.commit()
        hub.broadcast_sync(
            {
                "type": "notification.created",
                "payload": {"title": f"Projektstatus {project.name}", "desktop": True},
            }
        )
        return {
            "project_id": project_id,
            "summary": summary,
            "progress_percent": project.progress_percent,
            "open_tasks": open_count,
            "failed_tasks": failed,
            "milestones_done": sum(1 for m in milestones if m.is_done),
            "milestones_total": len(milestones),
            "open_issues": int(issues_open),
            "generated_at": datetime.now(timezone.utc).isoformat(),
        }

    def list_files(self, project_id: int) -> list[dict[str, Any]]:
        root = project_root(project_id)
        entries = []
        for path in sorted(root.rglob("*")):
            if path.is_file():
                rel = path.relative_to(root).as_posix()
                entries.append({"path": rel, "size": path.stat().st_size})
        return entries

    def detail(self, project_id: int) -> dict[str, Any]:
        project = self.recompute_progress(project_id)
        tasks = self.db.scalars(select(Task).where(Task.project_id == project_id)).all()
        milestones = self.db.scalars(
            select(Milestone).where(Milestone.project_id == project_id).order_by(Milestone.id)
        ).all()
        changes = self.db.scalars(
            select(ProjectChange)
            .where(ProjectChange.project_id == project_id)
            .order_by(ProjectChange.id.desc())
            .limit(50)
        ).all()
        issues = self.db.scalars(
            select(ProjectIssue).where(ProjectIssue.project_id == project_id).order_by(ProjectIssue.id.desc())
        ).all()
        deps = []
        for task in tasks:
            for blocker in self.blocking_dependencies(task.id):
                deps.append({"task_id": task.id, "blocked_by": blocker.id, "blocker_title": blocker.title})
        return {
            "id": project.id,
            "name": project.name,
            "description": project.description,
            "status": project.status,
            "progress_percent": project.progress_percent,
            "deadline": project.deadline,
            "owner_employee_id": project.owner_employee_id,
            "tags": project.tags or [],
            "tasks": [
                {
                    "id": t.id,
                    "title": t.title,
                    "status": t.status,
                    "parent_task_id": t.parent_task_id,
                    "deadline": t.deadline,
                    "progress_percent": t.progress_percent,
                    "milestone_id": t.milestone_id,
                }
                for t in tasks
            ],
            "milestones": [
                {
                    "id": m.id,
                    "title": m.title,
                    "description": m.description,
                    "due_at": m.due_at,
                    "is_done": m.is_done,
                }
                for m in milestones
            ],
            "dependencies_blocking": deps,
            "changes": [
                {
                    "id": c.id,
                    "actor": c.actor,
                    "change_type": c.change_type,
                    "summary": c.summary,
                    "created_at": c.created_at,
                }
                for c in changes
            ],
            "issues": [
                {
                    "id": i.id,
                    "title": i.title,
                    "body": i.body,
                    "severity": i.severity,
                    "status": i.status,
                    "task_id": i.task_id,
                }
                for i in issues
            ],
            "files": self.list_files(project_id),
        }
