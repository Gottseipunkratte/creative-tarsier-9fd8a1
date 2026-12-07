from __future__ import annotations

from datetime import datetime
from typing import Any, Optional

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.types import JSON

from app.db.session import Base


class OfficeRoom(Base):
    __tablename__ = "office_rooms"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    key: Mapped[str] = mapped_column(String(80), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    room_type: Mapped[str] = mapped_column(String(40), default="work")  # work|meeting|break|special|ceo|reception
    # Grid rectangle in tile coordinates
    x: Mapped[int] = mapped_column(Integer, default=0)
    y: Mapped[int] = mapped_column(Integer, default=0)
    width: Mapped[int] = mapped_column(Integer, default=8)
    height: Mapped[int] = mapped_column(Integer, default=6)
    color: Mapped[str] = mapped_column(String(20), default="#d9e2e8")
    department_id: Mapped[Optional[int]] = mapped_column(ForeignKey("departments.id"), nullable=True)
    is_custom: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class OfficeFurniture(Base):
    __tablename__ = "office_furniture"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    room_id: Mapped[int] = mapped_column(ForeignKey("office_rooms.id"), nullable=False)
    kind: Mapped[str] = mapped_column(String(40), nullable=False)  # desk|chair|plant|sofa|server|shelf|table
    label: Mapped[str] = mapped_column(String(80), default="")
    tile_x: Mapped[int] = mapped_column(Integer, default=0)
    tile_y: Mapped[int] = mapped_column(Integer, default=0)
    rotation: Mapped[int] = mapped_column(Integer, default=0)
    blocking: Mapped[bool] = mapped_column(Boolean, default=True)
    meta: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)


class EmployeePresence(Base):
    """Position und visuelle Aktivitaet im Buero (gekoppelt an work_status)."""

    __tablename__ = "employee_presence"

    employee_id: Mapped[int] = mapped_column(ForeignKey("employees.id"), primary_key=True)
    room_id: Mapped[Optional[int]] = mapped_column(ForeignKey("office_rooms.id"), nullable=True)
    tile_x: Mapped[float] = mapped_column(Float, default=2.0)
    tile_y: Mapped[float] = mapped_column(Float, default=2.0)
    target_tile_x: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    target_tile_y: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    visual_activity: Mapped[str] = mapped_column(String(40), default="waiting")
    # waiting|working|writing|phone|meeting|walking|break|documents|error
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class Meeting(Base):
    __tablename__ = "meetings"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    topic: Mapped[str] = mapped_column(Text, default="")
    room_id: Mapped[Optional[int]] = mapped_column(ForeignKey("office_rooms.id"), nullable=True)
    status: Mapped[str] = mapped_column(String(40), default="geplant")
    # geplant|laufend|abgestimmt|abgeschlossen|abgebrochen
    protocol: Mapped[str] = mapped_column(Text, default="")
    decisions: Mapped[list[Any]] = mapped_column(JSON, default=list)
    created_by: Mapped[str] = mapped_column(String(80), default="ceo")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    started_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    ended_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)


class MeetingParticipant(Base):
    __tablename__ = "meeting_participants"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    meeting_id: Mapped[int] = mapped_column(ForeignKey("meetings.id"), nullable=False)
    employee_id: Mapped[Optional[int]] = mapped_column(ForeignKey("employees.id"), nullable=True)
    participant_key: Mapped[str] = mapped_column(String(80), nullable=False)  # ceo | employee:ID
    role: Mapped[str] = mapped_column(String(40), default="teilnehmer")


class MeetingMessage(Base):
    __tablename__ = "meeting_messages"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    meeting_id: Mapped[int] = mapped_column(ForeignKey("meetings.id"), nullable=False, index=True)
    speaker_key: Mapped[str] = mapped_column(String(80), nullable=False)
    employee_id: Mapped[Optional[int]] = mapped_column(ForeignKey("employees.id"), nullable=True)
    body: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class MeetingVote(Base):
    __tablename__ = "meeting_votes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    meeting_id: Mapped[int] = mapped_column(ForeignKey("meetings.id"), nullable=False)
    question: Mapped[str] = mapped_column(Text, nullable=False)
    options: Mapped[list[Any]] = mapped_column(JSON, default=list)
    ballots: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)  # participant_key -> option
    is_open: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())