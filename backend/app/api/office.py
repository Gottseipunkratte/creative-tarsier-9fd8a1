from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.entities import Employee
from app.models.office import EmployeePresence, OfficeFurniture, OfficeRoom
from app.office.layout import MAP_HEIGHT, MAP_WIDTH, TILE_SIZE, activity_for_status, default_furniture_for_room
from app.office.pathfinding import astar, build_walkability
from app.services.logging import log_action
from app.websocket.hub import hub

router = APIRouter()


class RoomCreate(BaseModel):
    key: str
    name: str
    room_type: str = "work"
    x: int
    y: int
    width: int = 8
    height: int = 6
    color: str = "#d9e2e8"
    with_furniture: bool = True


class FurnitureCreate(BaseModel):
    room_id: int
    kind: str
    label: str = ""
    tile_x: int
    tile_y: int
    rotation: int = 0
    blocking: bool = True
    meta: dict[str, Any] = Field(default_factory=dict)


class PresenceUpdate(BaseModel):
    tile_x: float
    tile_y: float
    room_id: int | None = None
    visual_activity: str | None = None


class PathRequest(BaseModel):
    start_x: int
    start_y: int
    goal_x: int
    goal_y: int


def _serialize_room(room: OfficeRoom) -> dict:
    return {
        "id": room.id,
        "key": room.key,
        "name": room.name,
        "room_type": room.room_type,
        "x": room.x,
        "y": room.y,
        "width": room.width,
        "height": room.height,
        "color": room.color,
        "department_id": room.department_id,
        "is_custom": room.is_custom,
    }


@router.get("/layout")
def get_layout(db: Session = Depends(get_db)) -> dict:
    rooms = list(db.scalars(select(OfficeRoom).order_by(OfficeRoom.id)).all())
    furniture = list(db.scalars(select(OfficeFurniture).order_by(OfficeFurniture.id)).all())
    employees = list(db.scalars(select(Employee).where(Employee.is_active.is_(True))).all())
    presence_rows = {p.employee_id: p for p in db.scalars(select(EmployeePresence)).all()}

    # Presence sicherstellen
    for emp in employees:
        if emp.id not in presence_rows:
            room = next((r for r in rooms if r.room_type == "work"), rooms[0] if rooms else None)
            p = EmployeePresence(
                employee_id=emp.id,
                room_id=room.id if room else None,
                tile_x=(room.x + 2) if room else 2,
                tile_y=(room.y + 2) if room else 2,
                visual_activity=activity_for_status(emp.work_status),
            )
            db.add(p)
            presence_rows[emp.id] = p
    db.commit()

    walk = build_walkability(
        MAP_WIDTH,
        MAP_HEIGHT,
        [_serialize_room(r) for r in rooms],
        [
            {
                "tile_x": f.tile_x,
                "tile_y": f.tile_y,
                "blocking": f.blocking,
            }
            for f in furniture
        ],
    )
    return {
        "map": {"width": MAP_WIDTH, "height": MAP_HEIGHT, "tile_size": TILE_SIZE},
        "rooms": [_serialize_room(r) for r in rooms],
        "furniture": [
            {
                "id": f.id,
                "room_id": f.room_id,
                "kind": f.kind,
                "label": f.label,
                "tile_x": f.tile_x,
                "tile_y": f.tile_y,
                "rotation": f.rotation,
                "blocking": f.blocking,
                "meta": f.meta,
            }
            for f in furniture
        ],
        "employees": [
            {
                "id": e.id,
                "first_name": e.first_name,
                "last_name": e.last_name,
                "appearance": e.appearance,
                "gender": e.gender,
                "position": e.position,
                "personality": e.personality,
                "skills": e.skills,
                "specializations": e.specializations,
                "memory": e.memory,
                "work_status": e.work_status,
                "department_id": e.department_id,
                "presence": {
                    "room_id": presence_rows[e.id].room_id,
                    "tile_x": presence_rows[e.id].tile_x,
                    "tile_y": presence_rows[e.id].tile_y,
                    "visual_activity": presence_rows[e.id].visual_activity,
                },
            }
            for e in employees
            if e.id in presence_rows
        ],
        "walkability": walk,
    }


@router.post("/rooms", status_code=201)
def create_room(payload: RoomCreate, db: Session = Depends(get_db)) -> dict:
    if db.scalar(select(OfficeRoom).where(OfficeRoom.key == payload.key)):
        raise HTTPException(status_code=409, detail="Raum-Schlüssel existiert bereits")
    room = OfficeRoom(**payload.model_dump(exclude={"with_furniture"}), is_custom=True)
    db.add(room)
    db.flush()
    if payload.with_furniture:
        for item in default_furniture_for_room(payload.model_dump()):
            db.add(OfficeFurniture(room_id=room.id, **item))
    db.commit()
    db.refresh(room)
    log_action(db, action="office.room_created", details={"id": room.id, "key": room.key})
    hub.broadcast_sync({"type": "office.layout", "payload": {"room_id": room.id}})
    return _serialize_room(room)


@router.post("/furniture", status_code=201)
def add_furniture(payload: FurnitureCreate, db: Session = Depends(get_db)) -> dict:
    if db.get(OfficeRoom, payload.room_id) is None:
        raise HTTPException(status_code=404, detail="Raum nicht gefunden")
    item = OfficeFurniture(**payload.model_dump())
    db.add(item)
    db.commit()
    db.refresh(item)
    hub.broadcast_sync({"type": "office.layout", "payload": {"furniture_id": item.id}})
    return {"id": item.id, "kind": item.kind}


@router.delete("/furniture/{furniture_id}", status_code=204)
def delete_furniture(furniture_id: int, db: Session = Depends(get_db)) -> Response:
    item = db.get(OfficeFurniture, furniture_id)
    if not item:
        raise HTTPException(status_code=404, detail="Einrichtung nicht gefunden")
    db.delete(item)
    db.commit()
    hub.broadcast_sync({"type": "office.layout", "payload": {"deleted_furniture": furniture_id}})
    return Response(status_code=204)


@router.patch("/presence/{employee_id}")
def update_presence(employee_id: int, payload: PresenceUpdate, db: Session = Depends(get_db)) -> dict:
    if db.get(Employee, employee_id) is None:
        raise HTTPException(status_code=404, detail="Mitarbeiter nicht gefunden")
    presence = db.get(EmployeePresence, employee_id)
    if presence is None:
        presence = EmployeePresence(employee_id=employee_id)
        db.add(presence)
    presence.tile_x = payload.tile_x
    presence.tile_y = payload.tile_y
    if payload.room_id is not None:
        presence.room_id = payload.room_id
    if payload.visual_activity:
        presence.visual_activity = payload.visual_activity
    db.commit()
    hub.broadcast_sync(
        {
            "type": "office.presence",
            "payload": {
                "employee_id": employee_id,
                "tile_x": presence.tile_x,
                "tile_y": presence.tile_y,
                "visual_activity": presence.visual_activity,
            },
        }
    )
    return {"employee_id": employee_id, "tile_x": presence.tile_x, "tile_y": presence.tile_y}


@router.post("/path")
def compute_path(payload: PathRequest, db: Session = Depends(get_db)) -> dict:
    rooms = [_serialize_room(r) for r in db.scalars(select(OfficeRoom)).all()]
    furniture = [
        {"tile_x": f.tile_x, "tile_y": f.tile_y, "blocking": f.blocking}
        for f in db.scalars(select(OfficeFurniture)).all()
    ]
    grid = build_walkability(MAP_WIDTH, MAP_HEIGHT, rooms, furniture)
    path = astar(grid, (payload.start_x, payload.start_y), (payload.goal_x, payload.goal_y))
    return {"path": [{"x": x, "y": y} for x, y in path], "found": bool(path)}


@router.get("/status-map")
def status_map() -> dict:
    from app.office.layout import STATUS_TO_ACTIVITY, TOOL_ACTIVITY_HINTS

    return {"status_to_activity": STATUS_TO_ACTIVITY, "tool_hints": TOOL_ACTIVITY_HINTS}