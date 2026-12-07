from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.entities import AiProvider, Employee, Task
from app.models.enums import TaskStatus, WorkStatus
from app.models.office import Meeting, MeetingMessage, MeetingParticipant, MeetingVote, EmployeePresence, OfficeRoom
from app.office.layout import activity_for_status
from app.providers.base import ChatMessage, ProviderError
from app.providers.factory import build_provider
from app.security.crypto import decrypt_secret
from app.services.logging import log_action
from app.websocket.hub import hub


class MeetingError(Exception):
    def __init__(self, code: str, message: str) -> None:
        self.code = code
        self.message = message
        super().__init__(message)


class MeetingService:
    def __init__(self, db: Session) -> None:
        self.db = db

    def create(
        self,
        *,
        title: str,
        topic: str,
        participant_keys: list[str],
        room_id: int | None = None,
    ) -> Meeting:
        if room_id is None:
            room = self.db.scalar(select(OfficeRoom).where(OfficeRoom.room_type == "meeting"))
            room_id = room.id if room else None
        meeting = Meeting(title=title, topic=topic, room_id=room_id, status="geplant")
        self.db.add(meeting)
        self.db.flush()
        keys = list(dict.fromkeys(["ceo", *participant_keys]))
        for key in keys:
            employee_id = int(key.split(":")[1]) if key.startswith("employee:") else None
            self.db.add(
                MeetingParticipant(
                    meeting_id=meeting.id,
                    employee_id=employee_id,
                    participant_key=key,
                )
            )
        self.db.commit()
        self.db.refresh(meeting)
        log_action(self.db, action="meeting.created", details={"id": meeting.id, "title": title})
        hub.broadcast_sync({"type": "meeting.updated", "payload": {"meeting_id": meeting.id}})
        return meeting

    def start(self, meeting_id: int) -> Meeting:
        meeting = self.db.get(Meeting, meeting_id)
        if meeting is None:
            raise MeetingError("not_found", "Besprechung nicht gefunden")
        meeting.status = "laufend"
        meeting.started_at = datetime.now(timezone.utc)
        participants = self.db.scalars(
            select(MeetingParticipant).where(MeetingParticipant.meeting_id == meeting_id)
        ).all()
        room = self.db.get(OfficeRoom, meeting.room_id) if meeting.room_id else None
        for participant in participants:
            if participant.employee_id is None:
                continue
            emp = self.db.get(Employee, participant.employee_id)
            if emp is None:
                continue
            emp.work_status = WorkStatus.MEETING
            presence = self.db.get(EmployeePresence, emp.id)
            if presence is None:
                presence = EmployeePresence(employee_id=emp.id)
                self.db.add(presence)
            if room is not None:
                presence.room_id = room.id
                presence.tile_x = room.x + 2 + (emp.id % max(1, room.width - 4))
                presence.tile_y = room.y + 2 + (emp.id % max(1, room.height - 4))
            presence.visual_activity = "meeting"
        self.db.commit()
        self.db.refresh(meeting)
        hub.broadcast_sync({"type": "meeting.updated", "payload": {"meeting_id": meeting.id, "status": "laufend"}})
        hub.broadcast_sync({"type": "office.presence", "payload": {"meeting_id": meeting.id}})
        return meeting

    async def discuss_round(self, meeting_id: int) -> list[MeetingMessage]:
        """Jede KI-Teilnehmerin/Teilnehmer aeussert sich gemaess Persoenlichkeit (echter Provider)."""
        meeting = self.db.get(Meeting, meeting_id)
        if meeting is None or meeting.status != "laufend":
            raise MeetingError("invalid_state", "Besprechung nicht laufend")
        participants = self.db.scalars(
            select(MeetingParticipant).where(MeetingParticipant.meeting_id == meeting_id)
        ).all()
        history = self.db.scalars(
            select(MeetingMessage)
            .where(MeetingMessage.meeting_id == meeting_id)
            .order_by(MeetingMessage.id.asc())
        ).all()
        transcript = "\n".join(f"{m.speaker_key}: {m.body}" for m in history[-12:])
        created: list[MeetingMessage] = []

        for participant in participants:
            if participant.employee_id is None:
                continue
            employee = self.db.get(Employee, participant.employee_id)
            if employee is None or not employee.is_active:
                continue
            if employee.provider_id is None or not employee.model_name:
                msg = MeetingMessage(
                    meeting_id=meeting_id,
                    speaker_key=participant.participant_key,
                    employee_id=employee.id,
                    body=(
                        f"[Kein Provider] Als {employee.position or 'Mitarbeiter'} "
                        f"({employee.personality or 'sachlich'}) kann ich zum Thema "
                        f"„{meeting.topic}“ ohne KI-Anbindung nichts Neues beitragen."
                    ),
                )
                self.db.add(msg)
                created.append(msg)
                continue

            provider_row = self.db.get(AiProvider, employee.provider_id)
            if provider_row is None or not provider_row.is_enabled:
                continue
            api_key = decrypt_secret(provider_row.api_key_encrypted) if provider_row.api_key_encrypted else None
            provider = build_provider(
                provider_row.provider_type,
                api_key=api_key,
                base_url=provider_row.base_url,
                settings=provider_row.settings or {},
            )
            system = (
                employee.system_prompt
                or (
                    f"Du bist {employee.first_name} {employee.last_name}, {employee.position}. "
                    f"Persönlichkeit: {employee.personality}. Argumentiere kurz auf Deutsch."
                )
            )
            try:
                result = await provider.chat(
                    [
                        ChatMessage(role="system", content=system),
                        ChatMessage(
                            role="user",
                            content=(
                                f"Besprechung: {meeting.title}\nThema: {meeting.topic}\n\n"
                                f"Bisheriger Verlauf:\n{transcript or '(noch leer)'}\n\n"
                                "Gib einen kurzen Redebeitrag (2-4 Saetze) aus deiner Rolle."
                            ),
                        ),
                    ],
                    model=employee.model_name,
                    max_tokens=300,
                )
                body = result.content.strip()
            except ProviderError as exc:
                body = f"[Provider-Fehler] {exc.code}: {exc.message}"
            except Exception as exc:  # noqa: BLE001
                body = f"[Fehler] {exc}"

            msg = MeetingMessage(
                meeting_id=meeting_id,
                speaker_key=participant.participant_key,
                employee_id=employee.id,
                body=body,
            )
            self.db.add(msg)
            created.append(msg)
            transcript += f"\n{participant.participant_key}: {body}"

        self.db.commit()
        for msg in created:
            self.db.refresh(msg)
            hub.broadcast_sync(
                {
                    "type": "meeting.message",
                    "payload": {
                        "meeting_id": meeting_id,
                        "message_id": msg.id,
                        "speaker_key": msg.speaker_key,
                        "body": msg.body[:200],
                    },
                }
            )
        return created

    def add_user_message(self, meeting_id: int, body: str) -> MeetingMessage:
        meeting = self.db.get(Meeting, meeting_id)
        if meeting is None or meeting.status != "laufend":
            raise MeetingError("invalid_state", "Besprechung nicht laufend")
        msg = MeetingMessage(meeting_id=meeting_id, speaker_key="ceo", body=body)
        self.db.add(msg)
        self.db.commit()
        self.db.refresh(msg)
        hub.broadcast_sync(
            {"type": "meeting.message", "payload": {"meeting_id": meeting_id, "message_id": msg.id}}
        )
        return msg

    def open_vote(self, meeting_id: int, question: str, options: list[str]) -> MeetingVote:
        meeting = self.db.get(Meeting, meeting_id)
        if meeting is None:
            raise MeetingError("not_found", "Besprechung nicht gefunden")
        vote = MeetingVote(meeting_id=meeting_id, question=question, options=options, ballots={}, is_open=True)
        meeting.status = "abgestimmt"
        self.db.add(vote)
        self.db.commit()
        self.db.refresh(vote)
        hub.broadcast_sync({"type": "meeting.vote", "payload": {"meeting_id": meeting_id, "vote_id": vote.id}})
        return vote

    def cast_vote(self, vote_id: int, participant_key: str, option: str) -> MeetingVote:
        vote = self.db.get(MeetingVote, vote_id)
        if vote is None or not vote.is_open:
            raise MeetingError("invalid_vote", "Abstimmung nicht offen")
        if option not in (vote.options or []):
            raise MeetingError("invalid_option", "Ungültige Option")
        ballots = dict(vote.ballots or {})
        ballots[participant_key] = option
        vote.ballots = ballots
        self.db.commit()
        self.db.refresh(vote)
        return vote

    def decide(self, meeting_id: int, decisions: list[str]) -> Meeting:
        meeting = self.db.get(Meeting, meeting_id)
        if meeting is None:
            raise MeetingError("not_found", "Besprechung nicht gefunden")
        meeting.decisions = decisions
        messages = self.db.scalars(
            select(MeetingMessage).where(MeetingMessage.meeting_id == meeting_id).order_by(MeetingMessage.id)
        ).all()
        meeting.protocol = "\n".join(f"{m.speaker_key}: {m.body}" for m in messages)
        for vote in self.db.scalars(select(MeetingVote).where(MeetingVote.meeting_id == meeting_id)).all():
            vote.is_open = False
        self.db.commit()
        self.db.refresh(meeting)
        from app.brain.service import SecondBrainService

        brain = SecondBrainService(self.db)
        brain.capture(
            title=f"Protokoll: {meeting.title}",
            body=meeting.protocol or "",
            category="protokoll",
            source_type="protocol",
            source_ref=f"meeting:{meeting.id}",
            tags=["besprechung", "protokoll"],
        )
        for decision in decisions:
            brain.capture(
                title=f"Entscheidung: {decision[:120]}",
                body=decision,
                category="entscheidung",
                source_type="decision",
                source_ref=f"meeting:{meeting.id}",
                tags=["entscheidung", "besprechung"],
            )
        return meeting

    def finish(self, meeting_id: int, create_tasks: bool = True) -> dict[str, Any]:
        meeting = self.db.get(Meeting, meeting_id)
        if meeting is None:
            raise MeetingError("not_found", "Besprechung nicht gefunden")
        if not meeting.protocol:
            self.decide(meeting_id, list(meeting.decisions or []))
            meeting = self.db.get(Meeting, meeting_id)
        assert meeting is not None
        meeting.status = "abgeschlossen"
        meeting.ended_at = datetime.now(timezone.utc)
        created_tasks: list[int] = []
        if create_tasks:
            for decision in meeting.decisions or []:
                task = Task(
                    title=f"Aus Besprechung: {decision[:80]}",
                    description=f"Beschluss aus Besprechung #{meeting.id} „{meeting.title}“:\n{decision}",
                    status=TaskStatus.OFFEN,
                    tags=["besprechung", f"meeting:{meeting.id}"],
                )
                self.db.add(task)
                self.db.flush()
                created_tasks.append(task.id)
        # Presence zuruecksetzen
        participants = self.db.scalars(
            select(MeetingParticipant).where(MeetingParticipant.meeting_id == meeting_id)
        ).all()
        for participant in participants:
            if participant.employee_id is None:
                continue
            emp = self.db.get(Employee, participant.employee_id)
            if emp:
                emp.work_status = WorkStatus.IDLE
            presence = self.db.get(EmployeePresence, participant.employee_id)
            if presence:
                presence.visual_activity = activity_for_status("idle")
        self.db.commit()
        hub.broadcast_sync(
            {
                "type": "meeting.updated",
                "payload": {"meeting_id": meeting_id, "status": "abgeschlossen", "tasks": created_tasks},
            }
        )
        hub.broadcast_sync({"type": "office.presence", "payload": {}})
        return {"meeting_id": meeting_id, "task_ids": created_tasks, "protocol": meeting.protocol}