from __future__ import annotations

from sqlalchemy.orm import Session

from app.models.office import EmployeePresence
from app.office.layout import activity_for_status
from app.websocket.hub import hub


def sync_presence(
    db: Session,
    employee_id: int,
    work_status: str,
    *,
    last_tool: str | None = None,
) -> None:
    presence = db.get(EmployeePresence, employee_id)
    if presence is None:
        presence = EmployeePresence(employee_id=employee_id)
        db.add(presence)
    presence.visual_activity = activity_for_status(work_status, last_tool)
    if work_status == "working" and presence.visual_activity == "working":
        pass
    db.flush()
    hub.broadcast_sync(
        {
            "type": "office.presence",
            "payload": {
                "employee_id": employee_id,
                "visual_activity": presence.visual_activity,
                "work_status": work_status,
                "tile_x": presence.tile_x,
                "tile_y": presence.tile_y,
            },
        }
    )