from __future__ import annotations

import hashlib
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.entities import Employee, Task
from app.models.enums import TaskStatus
from app.models.phase2 import CollaborationEvent
from app.services.logging import log_action
from app.websocket.hub import hub


class CollaborationError(Exception):
    def __init__(self, code: str, message: str) -> None:
        self.code = code
        self.message = message
        super().__init__(message)


def _fingerprint(event_type: str, task_id: int, from_id: int, to_id: int | None, text: str) -> str:
    raw = f"{event_type}|{task_id}|{from_id}|{to_id}|{text.strip().lower()}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


class CollaborationService:
    MAX_CHAIN_DEPTH = 8

    def __init__(self, db: Session) -> None:
        self.db = db

    def _ensure_no_duplicate(self, fingerprint: str) -> None:
        existing = self.db.scalar(
            select(CollaborationEvent).where(CollaborationEvent.fingerprint == fingerprint)
        )
        if existing is not None:
            raise CollaborationError(
                "duplicate_collaboration",
                "Identische Weitergabe/Rückfrage bereits erfasst (Duplikatschutz).",
            )

    def _chain_depth(self, task_id: int) -> int:
        return len(
            self.db.scalars(
                select(CollaborationEvent).where(CollaborationEvent.task_id == task_id)
            ).all()
        )

    def handoff(
        self,
        *,
        from_employee: Employee,
        to_employee_id: int,
        task: Task,
        note: str = "",
    ) -> dict[str, Any]:
        to_employee = self.db.get(Employee, to_employee_id)
        if to_employee is None or not to_employee.is_active:
            raise CollaborationError("employee_not_found", "Ziel-Mitarbeiter nicht gefunden/aktiv")
        if to_employee.id == from_employee.id:
            raise CollaborationError("invalid_handoff", "Weitergabe an sich selbst ist nicht erlaubt")
        if self._chain_depth(task.id) >= self.MAX_CHAIN_DEPTH:
            raise CollaborationError("loop_guard", "Maximale Weitergabe-Kette erreicht (Loop-Schutz)")

        fp = _fingerprint("handoff", task.id, from_employee.id, to_employee.id, note)
        self._ensure_no_duplicate(fp)

        # Ping-Pong-Schutz: letzte Weitergabe war genau umgekehrt
        last = self.db.scalars(
            select(CollaborationEvent)
            .where(
                CollaborationEvent.task_id == task.id,
                CollaborationEvent.event_type == "handoff",
            )
            .order_by(CollaborationEvent.id.desc())
        ).first()
        if (
            last
            and last.from_employee_id == to_employee.id
            and last.to_employee_id == from_employee.id
        ):
            raise CollaborationError(
                "loop_guard",
                "Sofortige Rück-Weitergabe an den Absender ist blockiert (Loop-Schutz).",
            )

        task.assignee_id = to_employee.id
        if task.status in {TaskStatus.IN_BEARBEITUNG, TaskStatus.ZUGEWIESEN}:
            task.status = TaskStatus.ZUGEWIESEN
        event = CollaborationEvent(
            event_type="handoff",
            from_employee_id=from_employee.id,
            to_employee_id=to_employee.id,
            task_id=task.id,
            fingerprint=fp,
            payload={"note": note},
        )
        self.db.add(event)
        self.db.commit()
        self.db.refresh(event)
        log_action(
            self.db,
            action="collaboration.handoff",
            actor_type="employee",
            actor_id=str(from_employee.id),
            details={"task_id": task.id, "to": to_employee.id, "event_id": event.id},
        )
        hub.broadcast_sync(
            {
                "type": "task.updated",
                "payload": {"task_id": task.id, "handoff_to": to_employee.id},
            }
        )
        return {"event_id": event.id, "task_id": task.id, "assignee_id": to_employee.id}

    def ask_question(
        self,
        *,
        from_employee: Employee,
        to_employee_id: int,
        task: Task,
        question: str,
    ) -> dict[str, Any]:
        if not question.strip():
            raise CollaborationError("invalid_question", "Frage darf nicht leer sein")
        to_employee = self.db.get(Employee, to_employee_id)
        if to_employee is None:
            raise CollaborationError("employee_not_found", "Ziel-Mitarbeiter nicht gefunden")
        if self._chain_depth(task.id) >= self.MAX_CHAIN_DEPTH:
            raise CollaborationError("loop_guard", "Maximale Kollaborationskette erreicht")

        fp = _fingerprint("question", task.id, from_employee.id, to_employee.id, question)
        self._ensure_no_duplicate(fp)

        task.status = TaskStatus.WARTET_AUF_RUECKMELDUNG
        event = CollaborationEvent(
            event_type="question",
            from_employee_id=from_employee.id,
            to_employee_id=to_employee.id,
            task_id=task.id,
            fingerprint=fp,
            payload={"question": question},
        )
        self.db.add(event)
        self.db.commit()
        self.db.refresh(event)
        log_action(
            self.db,
            action="collaboration.question",
            actor_type="employee",
            actor_id=str(from_employee.id),
            details={"task_id": task.id, "to": to_employee.id, "event_id": event.id},
        )
        hub.broadcast_sync({"type": "task.updated", "payload": {"task_id": task.id}})
        return {"event_id": event.id, "status": task.status}

    def qm_return(
        self,
        *,
        from_employee: Employee,
        task: Task,
        feedback: str,
        to_employee_id: int | None = None,
    ) -> dict[str, Any]:
        target_id = to_employee_id or task.assignee_id
        if target_id is None:
            raise CollaborationError("no_assignee", "Kein Mitarbeiter für Überarbeitung gesetzt")
        if self._chain_depth(task.id) >= self.MAX_CHAIN_DEPTH:
            raise CollaborationError("loop_guard", "Maximale QM-Kette erreicht")

        fp = _fingerprint("qm_return", task.id, from_employee.id, target_id, feedback)
        self._ensure_no_duplicate(fp)

        task.status = TaskStatus.UEBERARBEITUNG
        task.assignee_id = target_id
        task.result_summary = (task.result_summary or "") + f"\n\n[QM] {feedback}"
        event = CollaborationEvent(
            event_type="qm_return",
            from_employee_id=from_employee.id,
            to_employee_id=target_id,
            task_id=task.id,
            fingerprint=fp,
            payload={"feedback": feedback},
        )
        self.db.add(event)
        self.db.commit()
        self.db.refresh(event)
        log_action(
            self.db,
            action="collaboration.qm_return",
            actor_type="employee",
            actor_id=str(from_employee.id),
            details={"task_id": task.id, "to": target_id, "event_id": event.id},
        )
        hub.broadcast_sync({"type": "task.updated", "payload": {"task_id": task.id, "qm": True}})
        return {"event_id": event.id, "status": task.status, "assignee_id": target_id}