from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.entities import Department
from app.schemas.dtos import DepartmentCreate, DepartmentOut, DepartmentUpdate
from app.services.logging import log_action

router = APIRouter()


@router.get("", response_model=list[DepartmentOut])
def list_departments(db: Session = Depends(get_db)) -> list[Department]:
    return list(db.scalars(select(Department).order_by(Department.name)).all())


@router.post("", response_model=DepartmentOut, status_code=201)
def create_department(payload: DepartmentCreate, db: Session = Depends(get_db)) -> Department:
    existing = db.scalar(select(Department).where(Department.name == payload.name))
    if existing:
        raise HTTPException(status_code=409, detail="Abteilung existiert bereits")
    dept = Department(name=payload.name, description=payload.description)
    db.add(dept)
    db.commit()
    db.refresh(dept)
    log_action(db, action="department.created", details={"id": dept.id, "name": dept.name})
    return dept


@router.get("/{department_id}", response_model=DepartmentOut)
def get_department(department_id: int, db: Session = Depends(get_db)) -> Department:
    dept = db.get(Department, department_id)
    if not dept:
        raise HTTPException(status_code=404, detail="Abteilung nicht gefunden")
    return dept


@router.patch("/{department_id}", response_model=DepartmentOut)
def update_department(
    department_id: int, payload: DepartmentUpdate, db: Session = Depends(get_db)
) -> Department:
    dept = db.get(Department, department_id)
    if not dept:
        raise HTTPException(status_code=404, detail="Abteilung nicht gefunden")
    data = payload.model_dump(exclude_unset=True)
    for key, value in data.items():
        setattr(dept, key, value)
    db.commit()
    db.refresh(dept)
    log_action(db, action="department.updated", details={"id": dept.id})
    return dept


@router.delete("/{department_id}", status_code=204)
def delete_department(department_id: int, db: Session = Depends(get_db)) -> None:
    dept = db.get(Department, department_id)
    if not dept:
        raise HTTPException(status_code=404, detail="Abteilung nicht gefunden")
    db.delete(dept)
    db.commit()
    log_action(db, action="department.deleted", details={"id": department_id})