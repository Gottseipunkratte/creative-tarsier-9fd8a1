from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.messenger.service import MessengerError, MessengerService

router = APIRouter()


class ChannelCreate(BaseModel):
    name: str
    channel_type: str = "group"
    member_keys: list[str] = Field(default_factory=lambda: ["ceo"])
    department_id: int | None = None
    project_id: int | None = None


class DmCreate(BaseModel):
    other_key: str  # employee:1


class MessageCreate(BaseModel):
    body: str
    sender_key: str = "ceo"
    sender_employee_id: int | None = None


@router.get("/channels")
def list_channels(db: Session = Depends(get_db)) -> list[dict]:
    channels = MessengerService(db).list_channels()
    return [
        {
            "id": c.id,
            "name": c.name,
            "channel_type": c.channel_type,
            "department_id": c.department_id,
            "project_id": c.project_id,
            "created_at": c.created_at.isoformat() if c.created_at else None,
        }
        for c in channels
    ]


@router.post("/channels", status_code=201)
def create_channel(payload: ChannelCreate, db: Session = Depends(get_db)) -> dict:
    channel = MessengerService(db).create_channel(
        name=payload.name,
        channel_type=payload.channel_type,
        member_keys=payload.member_keys,
        department_id=payload.department_id,
        project_id=payload.project_id,
    )
    return {"id": channel.id, "name": channel.name, "channel_type": channel.channel_type}


@router.post("/dm", status_code=201)
def create_dm(payload: DmCreate, db: Session = Depends(get_db)) -> dict:
    channel = MessengerService(db).ensure_dm(payload.other_key)
    return {"id": channel.id, "name": channel.name, "channel_type": channel.channel_type}


@router.get("/channels/{channel_id}/messages")
def channel_history(channel_id: int, limit: int = 100, db: Session = Depends(get_db)) -> list[dict]:
    return MessengerService(db).history(channel_id, limit=limit)


@router.post("/channels/{channel_id}/messages", status_code=201)
def post_message(channel_id: int, payload: MessageCreate, db: Session = Depends(get_db)) -> dict:
    try:
        message = MessengerService(db).post_message(
            channel_id=channel_id,
            body=payload.body,
            sender_key=payload.sender_key,
            sender_employee_id=payload.sender_employee_id,
        )
    except MessengerError as exc:
        raise HTTPException(status_code=404, detail=exc.message) from exc
    return {"id": message.id, "body": message.body, "channel_id": channel_id}


@router.post("/channels/{channel_id}/messages/upload", status_code=201)
async def post_message_with_attachment(
    channel_id: int,
    body: str = Form(""),
    sender_key: str = Form("ceo"),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
) -> dict:
    tmp = Path("/tmp") / f"upload_{file.filename}"
    content = await file.read()
    tmp.write_bytes(content)
    try:
        message = MessengerService(db).post_message(
            channel_id=channel_id,
            body=body or f"Anhang: {file.filename}",
            sender_key=sender_key,
            attachment_path=tmp,
            attachment_name=file.filename,
            content_type=file.content_type or "application/octet-stream",
        )
    except MessengerError as exc:
        raise HTTPException(status_code=404, detail=exc.message) from exc
    finally:
        tmp.unlink(missing_ok=True)
    return {"id": message.id, "channel_id": channel_id, "filename": file.filename}


@router.get("/search")
def search_messages(q: str, limit: int = 50, db: Session = Depends(get_db)) -> list[dict]:
    return MessengerService(db).search(q, limit=limit)