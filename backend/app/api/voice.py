from __future__ import annotations

import shutil
from pathlib import Path
from typing import Any, Optional

from fastapi import APIRouter, Depends, File, Form, UploadFile
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.db.session import get_db
from app.models.phase4 import VoiceMessage
from app.services.logging import log_action

router = APIRouter()


def transcription_available() -> dict[str, Any]:
    """Lokale Transkription nur wenn Whisper/faster-whisper oder `whisper` CLI da ist."""
    if shutil.which("whisper"):
        return {"available": True, "engine": "whisper-cli"}
    try:
        import faster_whisper  # noqa: F401

        return {"available": True, "engine": "faster-whisper"}
    except Exception:
        pass
    try:
        import whisper  # noqa: F401

        return {"available": True, "engine": "openai-whisper"}
    except Exception:
        pass
    return {
        "available": False,
        "engine": None,
        "message": "Transkription deaktiviert – kein lokales Whisper/faster-whisper verfügbar",
    }


@router.get("/status")
def voice_status() -> dict[str, Any]:
    info = transcription_available()
    return {
        "recording_supported": True,
        "transcription": info,
        "note": "Aufnahme im Browser möglich; Transkription nur lokal wenn Engine vorhanden",
    }


@router.get("")
def list_voice(db: Session = Depends(get_db)) -> list[dict[str, Any]]:
    rows = db.scalars(select(VoiceMessage).order_by(VoiceMessage.id.desc()).limit(50)).all()
    return [
        {
            "id": v.id,
            "channel_id": v.channel_id,
            "sender_key": v.sender_key,
            "duration_ms": v.duration_ms,
            "transcript": v.transcript,
            "transcription_status": v.transcription_status,
            "created_at": v.created_at,
        }
        for v in rows
    ]


@router.post("")
async def upload_voice(
    file: UploadFile = File(...),
    channel_id: Optional[int] = Form(default=None),
    sender_key: str = Form(default="ceo"),
    duration_ms: int = Form(default=0),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    settings = get_settings()
    voice_dir = settings.data_dir / "voice"
    voice_dir.mkdir(parents=True, exist_ok=True)
    safe_name = Path(file.filename or "voice.webm").name
    target = voice_dir / f"{sender_key}_{safe_name}"
    content = await file.read()
    target.write_bytes(content)

    status_info = transcription_available()
    transcript = None
    status = "unavailable"
    if status_info["available"]:
        status = "pending"
        # Keine erfundene Transkription – nur markieren; echte Engine optional
        try:
            if status_info["engine"] == "whisper-cli" and shutil.which("whisper"):
                # CLI-Aufruf bewusst nicht erzwungen (kann lange dauern); Status bleibt pending
                status = "pending"
            else:
                status = "pending"
        except Exception:
            status = "failed"

    msg = VoiceMessage(
        channel_id=channel_id,
        sender_key=sender_key,
        storage_path=str(target),
        duration_ms=duration_ms,
        transcript=transcript,
        transcription_status=status if status_info["available"] else "unavailable",
    )
    db.add(msg)
    db.commit()
    db.refresh(msg)
    log_action(
        db,
        action="voice.uploaded",
        details={"id": msg.id, "transcription_status": msg.transcription_status},
    )
    return {
        "id": msg.id,
        "transcription_status": msg.transcription_status,
        "transcript": msg.transcript,
        "transcription": status_info,
    }
