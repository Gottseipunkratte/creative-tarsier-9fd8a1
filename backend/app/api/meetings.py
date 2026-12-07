from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.office import Meeting, MeetingMessage, MeetingParticipant, MeetingVote
from app.office.meetings import MeetingError, MeetingService

router = APIRouter()


class MeetingCreate(BaseModel):
    title: str
    topic: str = ""
    participant_keys: list[str] = Field(default_factory=list)
    room_id: int | None = None


class UserMessageIn(BaseModel):
    body: str


class VoteCreate(BaseModel):
    question: str
    options: list[str]


class BallotIn(BaseModel):
    participant_key: str = "ceo"
    option: str


class DecideIn(BaseModel):
    decisions: list[str] = Field(default_factory=list)


@router.get("")
def list_meetings(db: Session = Depends(get_db)) -> list[dict]:
    rows = db.scalars(select(Meeting).order_by(Meeting.id.desc())).all()
    return [
        {
            "id": m.id,
            "title": m.title,
            "topic": m.topic,
            "room_id": m.room_id,
            "status": m.status,
            "created_at": m.created_at.isoformat() if m.created_at else None,
        }
        for m in rows
    ]


@router.post("", status_code=201)
def create_meeting(payload: MeetingCreate, db: Session = Depends(get_db)) -> dict:
    meeting = MeetingService(db).create(
        title=payload.title,
        topic=payload.topic,
        participant_keys=payload.participant_keys,
        room_id=payload.room_id,
    )
    return {"id": meeting.id, "title": meeting.title, "status": meeting.status, "room_id": meeting.room_id}


@router.get("/{meeting_id}")
def get_meeting(meeting_id: int, db: Session = Depends(get_db)) -> dict:
    meeting = db.get(Meeting, meeting_id)
    if not meeting:
        raise HTTPException(status_code=404, detail="Besprechung nicht gefunden")
    participants = db.scalars(
        select(MeetingParticipant).where(MeetingParticipant.meeting_id == meeting_id)
    ).all()
    messages = db.scalars(
        select(MeetingMessage).where(MeetingMessage.meeting_id == meeting_id).order_by(MeetingMessage.id)
    ).all()
    votes = db.scalars(select(MeetingVote).where(MeetingVote.meeting_id == meeting_id)).all()
    return {
        "id": meeting.id,
        "title": meeting.title,
        "topic": meeting.topic,
        "room_id": meeting.room_id,
        "status": meeting.status,
        "protocol": meeting.protocol,
        "decisions": meeting.decisions,
        "participants": [
            {"key": p.participant_key, "employee_id": p.employee_id, "role": p.role} for p in participants
        ],
        "messages": [
            {
                "id": m.id,
                "speaker_key": m.speaker_key,
                "employee_id": m.employee_id,
                "body": m.body,
                "created_at": m.created_at.isoformat() if m.created_at else None,
            }
            for m in messages
        ],
        "votes": [
            {
                "id": v.id,
                "question": v.question,
                "options": v.options,
                "ballots": v.ballots,
                "is_open": v.is_open,
            }
            for v in votes
        ],
    }


@router.post("/{meeting_id}/start")
def start_meeting(meeting_id: int, db: Session = Depends(get_db)) -> dict:
    try:
        meeting = MeetingService(db).start(meeting_id)
    except MeetingError as exc:
        raise HTTPException(status_code=400, detail={"code": exc.code, "message": exc.message}) from exc
    return {"id": meeting.id, "status": meeting.status}


@router.post("/{meeting_id}/discuss")
async def discuss(meeting_id: int, db: Session = Depends(get_db)) -> dict:
    try:
        messages = await MeetingService(db).discuss_round(meeting_id)
    except MeetingError as exc:
        raise HTTPException(status_code=400, detail={"code": exc.code, "message": exc.message}) from exc
    return {
        "messages": [
            {"id": m.id, "speaker_key": m.speaker_key, "body": m.body} for m in messages
        ]
    }


@router.post("/{meeting_id}/messages")
def user_message(meeting_id: int, payload: UserMessageIn, db: Session = Depends(get_db)) -> dict:
    try:
        msg = MeetingService(db).add_user_message(meeting_id, payload.body)
    except MeetingError as exc:
        raise HTTPException(status_code=400, detail={"code": exc.code, "message": exc.message}) from exc
    return {"id": msg.id, "body": msg.body}


@router.post("/{meeting_id}/votes")
def create_vote(meeting_id: int, payload: VoteCreate, db: Session = Depends(get_db)) -> dict:
    try:
        vote = MeetingService(db).open_vote(meeting_id, payload.question, payload.options)
    except MeetingError as exc:
        raise HTTPException(status_code=400, detail={"code": exc.code, "message": exc.message}) from exc
    return {"id": vote.id, "question": vote.question, "options": vote.options}


@router.post("/votes/{vote_id}/ballot")
def ballot(vote_id: int, payload: BallotIn, db: Session = Depends(get_db)) -> dict:
    try:
        vote = MeetingService(db).cast_vote(vote_id, payload.participant_key, payload.option)
    except MeetingError as exc:
        raise HTTPException(status_code=400, detail={"code": exc.code, "message": exc.message}) from exc
    return {"id": vote.id, "ballots": vote.ballots}


@router.post("/{meeting_id}/decide")
def decide(meeting_id: int, payload: DecideIn, db: Session = Depends(get_db)) -> dict:
    try:
        meeting = MeetingService(db).decide(meeting_id, payload.decisions)
    except MeetingError as exc:
        raise HTTPException(status_code=400, detail={"code": exc.code, "message": exc.message}) from exc
    return {"id": meeting.id, "decisions": meeting.decisions, "protocol": meeting.protocol}


@router.post("/{meeting_id}/finish")
def finish(meeting_id: int, create_tasks: bool = True, db: Session = Depends(get_db)) -> dict:
    try:
        return MeetingService(db).finish(meeting_id, create_tasks=create_tasks)
    except MeetingError as exc:
        raise HTTPException(status_code=400, detail={"code": exc.code, "message": exc.message}) from exc