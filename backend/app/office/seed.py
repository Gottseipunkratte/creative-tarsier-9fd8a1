from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.office import OfficeFurniture, OfficeRoom
from app.office.layout import DEFAULT_ROOMS, default_furniture_for_room


def seed_office(db: Session) -> None:
    existing = db.scalar(select(OfficeRoom).limit(1))
    if existing is not None:
        return
    for room_data in DEFAULT_ROOMS:
        room = OfficeRoom(**room_data, is_custom=False)
        db.add(room)
        db.flush()
        for furniture in default_furniture_for_room(room_data):
            db.add(OfficeFurniture(room_id=room.id, **furniture))
    db.commit()