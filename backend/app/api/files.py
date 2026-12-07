from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.entities import Employee
from app.sandbox.executor import SandboxError, resolve_safe_path, workspace_root
from app.tools import files_tools
from app.tools.base import ToolContext

router = APIRouter()


@router.get("/workspaces/{employee_id}")
def list_workspace(employee_id: int, path: str = ".", db: Session = Depends(get_db)) -> dict:
    employee = db.get(Employee, employee_id)
    if employee is None:
        raise HTTPException(status_code=404, detail="Mitarbeiter nicht gefunden")
    workspace_root(employee_id)
    result = files_tools.files_list(ToolContext(db=db, employee=employee), {"path": path})
    if not result.ok:
        raise HTTPException(status_code=400, detail=result.error)
    return result.data


@router.get("/workspaces/{employee_id}/read")
def read_workspace_file(employee_id: int, path: str, db: Session = Depends(get_db)) -> dict:
    employee = db.get(Employee, employee_id)
    if employee is None:
        raise HTTPException(status_code=404, detail="Mitarbeiter nicht gefunden")
    result = files_tools.files_read(ToolContext(db=db, employee=employee), {"path": path})
    if not result.ok:
        raise HTTPException(status_code=400, detail=result.error)
    return result.data


@router.get("/workspaces/{employee_id}/absolute")
def absolute_path(employee_id: int, path: str = ".", db: Session = Depends(get_db)) -> dict:
    if db.get(Employee, employee_id) is None:
        raise HTTPException(status_code=404, detail="Mitarbeiter nicht gefunden")
    try:
        resolved = resolve_safe_path(employee_id, path)
    except SandboxError as exc:
        raise HTTPException(status_code=400, detail=exc.message) from exc
    return {"path": str(resolved)}