from __future__ import annotations

from typing import Any

from sqlalchemy.orm import Session

from app.models.entities import ActionLog
from app.models.enums import ActorType
from app.websocket.hub import hub


def log_action(
    db: Session,
    *,
    action: str,
    details: dict[str, Any] | None = None,
    actor_type: ActorType | str = ActorType.USER,
    actor_id: str | None = "ceo",
    broadcast: bool = True,
) -> ActionLog:
    entry = ActionLog(
        actor_type=str(actor_type),
        actor_id=actor_id,
        action=action,
        details=details or {},
    )
    db.add(entry)
    db.commit()
    db.refresh(entry)
    if broadcast:
        hub.broadcast_sync(
            {
                "type": "action.logged",
                "payload": {
                    "id": entry.id,
                    "action": entry.action,
                    "actor_type": entry.actor_type,
                    "actor_id": entry.actor_id,
                    "details": entry.details,
                    "created_at": entry.created_at.isoformat() if entry.created_at else None,
                },
            }
        )
    return entry