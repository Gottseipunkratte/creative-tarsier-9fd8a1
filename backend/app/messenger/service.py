from __future__ import annotations

import shutil
from pathlib import Path
from typing import Any

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.models.phase2 import ChannelMember, ChatAttachment, ChatChannel, ChatMessage
from app.services.logging import log_action
from app.websocket.hub import hub


class MessengerError(Exception):
    def __init__(self, code: str, message: str) -> None:
        self.code = code
        self.message = message
        super().__init__(message)


class MessengerService:
    def __init__(self, db: Session) -> None:
        self.db = db

    def create_channel(
        self,
        *,
        name: str,
        channel_type: str = "group",
        member_keys: list[str] | None = None,
        department_id: int | None = None,
        project_id: int | None = None,
    ) -> ChatChannel:
        channel = ChatChannel(
            name=name,
            channel_type=channel_type,
            department_id=department_id,
            project_id=project_id,
        )
        self.db.add(channel)
        self.db.flush()
        keys = member_keys or ["ceo"]
        for key in keys:
            employee_id = None
            if key.startswith("employee:"):
                employee_id = int(key.split(":", 1)[1])
            self.db.add(
                ChannelMember(channel_id=channel.id, employee_id=employee_id, member_key=key)
            )
        self.db.commit()
        self.db.refresh(channel)
        log_action(self.db, action="messenger.channel_created", details={"id": channel.id, "name": name})
        return channel

    def ensure_dm(self, other_key: str) -> ChatChannel:
        """DM zwischen ceo und other_key (employee:ID oder ceo)."""
        keys = sorted(["ceo", other_key])
        existing_channels = self.db.scalars(
            select(ChatChannel).where(ChatChannel.channel_type == "dm")
        ).all()
        for channel in existing_channels:
            members = self.db.scalars(
                select(ChannelMember).where(ChannelMember.channel_id == channel.id)
            ).all()
            member_keys = sorted(m.member_key for m in members)
            if member_keys == keys:
                return channel
        return self.create_channel(name=f"DM {'/'.join(keys)}", channel_type="dm", member_keys=keys)

    def list_channels(self) -> list[ChatChannel]:
        return list(
            self.db.scalars(
                select(ChatChannel).where(ChatChannel.is_archived.is_(False)).order_by(ChatChannel.id.desc())
            ).all()
        )

    def post_message(
        self,
        *,
        channel_id: int,
        body: str,
        sender_key: str = "ceo",
        sender_employee_id: int | None = None,
        attachment_path: Path | None = None,
        attachment_name: str | None = None,
        content_type: str = "application/octet-stream",
    ) -> ChatMessage:
        channel = self.db.get(ChatChannel, channel_id)
        if channel is None:
            raise MessengerError("channel_not_found", "Kanal nicht gefunden")
        message = ChatMessage(
            channel_id=channel_id,
            sender_key=sender_key,
            sender_employee_id=sender_employee_id,
            body=body,
        )
        self.db.add(message)
        self.db.flush()

        if attachment_path is not None:
            store = get_settings().data_dir / "attachments" / str(channel_id)
            store.mkdir(parents=True, exist_ok=True)
            filename = attachment_name or attachment_path.name
            dest = store / f"{message.id}_{filename}"
            shutil.copy2(attachment_path, dest)
            self.db.add(
                ChatAttachment(
                    message_id=message.id,
                    filename=filename,
                    content_type=content_type,
                    storage_path=str(dest),
                    size_bytes=dest.stat().st_size,
                )
            )

        self.db.commit()
        self.db.refresh(message)
        hub.broadcast_sync(
            {
                "type": "messenger.message",
                "payload": {
                    "channel_id": channel_id,
                    "message_id": message.id,
                    "sender_key": sender_key,
                    "body": body[:200],
                },
            }
        )
        return message

    def history(self, channel_id: int, limit: int = 100) -> list[dict[str, Any]]:
        messages = self.db.scalars(
            select(ChatMessage)
            .where(ChatMessage.channel_id == channel_id)
            .order_by(ChatMessage.id.desc())
            .limit(limit)
        ).all()
        result = []
        for msg in reversed(messages):
            attachments = self.db.scalars(
                select(ChatAttachment).where(ChatAttachment.message_id == msg.id)
            ).all()
            result.append(
                {
                    "id": msg.id,
                    "channel_id": msg.channel_id,
                    "sender_key": msg.sender_key,
                    "sender_employee_id": msg.sender_employee_id,
                    "body": msg.body,
                    "created_at": msg.created_at.isoformat() if msg.created_at else None,
                    "attachments": [
                        {
                            "id": a.id,
                            "filename": a.filename,
                            "content_type": a.content_type,
                            "size_bytes": a.size_bytes,
                        }
                        for a in attachments
                    ],
                }
            )
        return result

    def search(self, query: str, limit: int = 50) -> list[dict[str, Any]]:
        q = f"%{query}%"
        messages = self.db.scalars(
            select(ChatMessage).where(ChatMessage.body.ilike(q)).order_by(ChatMessage.id.desc()).limit(limit)
        ).all()
        return [
            {
                "id": m.id,
                "channel_id": m.channel_id,
                "sender_key": m.sender_key,
                "body": m.body,
                "created_at": m.created_at.isoformat() if m.created_at else None,
            }
            for m in messages
        ]