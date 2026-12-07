from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.entities import AgentJob
from app.schemas.dtos import AgentJobOut

router = APIRouter()


@router.get("", response_model=list[AgentJobOut])
def list_jobs(db: Session = Depends(get_db)) -> list[AgentJob]:
    return list(db.scalars(select(AgentJob).order_by(AgentJob.id.desc()).limit(200)).all())