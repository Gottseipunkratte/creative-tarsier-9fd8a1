from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.db.session import get_db
from app.models.entities import Department, Employee
from app.schemas.dtos import EmployeeCreate, EmployeeOut, EmployeeUpdate
from app.security.permissions import normalize_permissions
from app.services.logging import log_action

router = APIRouter()


class SpriteIn(BaseModel):
    body_color: str = "#4a90d9"
    hair_color: str = "#2c1810"
    outfit_color: str = "#2d6a4f"
    accent: str = "#f4a261"
    style: str = "office"  # office|casual|formal
    appearance_notes: str = ""



@router.get("", response_model=list[EmployeeOut])
def list_employees(db: Session = Depends(get_db)) -> list[Employee]:
    return list(db.scalars(select(Employee).order_by(Employee.last_name, Employee.first_name)).all())


@router.post("", response_model=EmployeeOut, status_code=201)
def create_employee(payload: EmployeeCreate, db: Session = Depends(get_db)) -> Employee:
    if payload.department_id is not None and db.get(Department, payload.department_id) is None:
        raise HTTPException(status_code=400, detail="Abteilung nicht gefunden")
    data = payload.model_dump()
    data["permissions"] = normalize_permissions(data.get("permissions"))
    employee = Employee(**data)
    db.add(employee)
    db.commit()
    db.refresh(employee)
    log_action(
        db,
        action="employee.created",
        details={"id": employee.id, "name": f"{employee.first_name} {employee.last_name}"},
    )
    return employee


@router.get("/{employee_id}", response_model=EmployeeOut)
def get_employee(employee_id: int, db: Session = Depends(get_db)) -> Employee:
    employee = db.get(Employee, employee_id)
    if not employee:
        raise HTTPException(status_code=404, detail="Mitarbeiter nicht gefunden")
    return employee


@router.patch("/{employee_id}", response_model=EmployeeOut)
def update_employee(
    employee_id: int, payload: EmployeeUpdate, db: Session = Depends(get_db)
) -> Employee:
    employee = db.get(Employee, employee_id)
    if not employee:
        raise HTTPException(status_code=404, detail="Mitarbeiter nicht gefunden")
    data = payload.model_dump(exclude_unset=True)
    if "permissions" in data:
        data["permissions"] = normalize_permissions(data["permissions"])
    if "department_id" in data and data["department_id"] is not None:
        if db.get(Department, data["department_id"]) is None:
            raise HTTPException(status_code=400, detail="Abteilung nicht gefunden")
    for key, value in data.items():
        setattr(employee, key, value.value if hasattr(value, "value") else value)
    db.commit()
    db.refresh(employee)
    log_action(db, action="employee.updated", details={"id": employee.id})
    return employee


@router.delete("/{employee_id}", status_code=204)
def delete_employee(employee_id: int, db: Session = Depends(get_db)) -> None:
    employee = db.get(Employee, employee_id)
    if not employee:
        raise HTTPException(status_code=404, detail="Mitarbeiter nicht gefunden")
    db.delete(employee)
    db.commit()
    log_action(db, action="employee.deleted", details={"id": employee_id})


@router.post("/{employee_id}/avatar", response_model=EmployeeOut)
async def upload_avatar(
    employee_id: int,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
) -> Employee:
    employee = db.get(Employee, employee_id)
    if not employee:
        raise HTTPException(status_code=404, detail="Mitarbeiter nicht gefunden")
    settings = get_settings()
    avatar_dir = settings.data_dir / "avatars"
    avatar_dir.mkdir(parents=True, exist_ok=True)
    suffix = Path(file.filename or "avatar.png").suffix.lower() or ".png"
    if suffix not in {".png", ".jpg", ".jpeg", ".webp", ".gif"}:
        raise HTTPException(status_code=400, detail="Nur Bilddateien erlaubt")
    target = avatar_dir / f"employee_{employee_id}{suffix}"
    content = await file.read()
    if len(content) > 5_000_000:
        raise HTTPException(status_code=400, detail="Datei zu groß (max. 5 MB)")
    target.write_bytes(content)
    employee.avatar_url = f"/api/employees/{employee_id}/avatar-file"
    db.commit()
    db.refresh(employee)
    log_action(db, action="employee.avatar_uploaded", details={"id": employee_id})
    return employee


@router.get("/{employee_id}/avatar-file")
def get_avatar_file(employee_id: int, db: Session = Depends(get_db)):
    from fastapi.responses import FileResponse

    employee = db.get(Employee, employee_id)
    if not employee:
        raise HTTPException(status_code=404, detail="Mitarbeiter nicht gefunden")
    avatar_dir = get_settings().data_dir / "avatars"
    matches = list(avatar_dir.glob(f"employee_{employee_id}.*"))
    if not matches:
        raise HTTPException(status_code=404, detail="Kein Profilbild")
    return FileResponse(matches[0])


@router.put("/{employee_id}/sprite", response_model=EmployeeOut)
def update_sprite(employee_id: int, payload: SpriteIn, db: Session = Depends(get_db)) -> Employee:
    employee = db.get(Employee, employee_id)
    if not employee:
        raise HTTPException(status_code=404, detail="Mitarbeiter nicht gefunden")
    employee.sprite_config = payload.model_dump()
    if payload.appearance_notes:
        employee.appearance = payload.appearance_notes
    db.commit()
    db.refresh(employee)
    log_action(db, action="employee.sprite_updated", details={"id": employee_id})
    return employee