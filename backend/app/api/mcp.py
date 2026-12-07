from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.phase2 import McpServer
from app.services.logging import log_action

router = APIRouter()


class McpServerCreate(BaseModel):
    name: str
    transport: str = "http"
    endpoint: str
    is_enabled: bool = True
    settings: dict[str, Any] = Field(default_factory=dict)


@router.get("")
def list_servers(db: Session = Depends(get_db)) -> list[dict]:
    rows = db.scalars(select(McpServer).order_by(McpServer.name)).all()
    return [
        {
            "id": r.id,
            "name": r.name,
            "transport": r.transport,
            "endpoint": r.endpoint,
            "is_enabled": r.is_enabled,
            "settings": r.settings,
        }
        for r in rows
    ]


@router.post("", status_code=201)
def create_server(payload: McpServerCreate, db: Session = Depends(get_db)) -> dict:
    existing = db.scalar(select(McpServer).where(McpServer.name == payload.name))
    if existing:
        raise HTTPException(status_code=409, detail="MCP-Server-Name bereits vergeben")
    row = McpServer(**payload.model_dump())
    db.add(row)
    db.commit()
    db.refresh(row)
    log_action(db, action="mcp.server_created", details={"id": row.id, "name": row.name})
    return {"id": row.id, "name": row.name}


@router.delete("/{server_id}", status_code=204)
def delete_server(server_id: int, db: Session = Depends(get_db)) -> None:
    row = db.get(McpServer, server_id)
    if not row:
        raise HTTPException(status_code=404, detail="MCP-Server nicht gefunden")
    db.delete(row)
    db.commit()