from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.entities import Department, Employee
from app.schemas.dtos import EmployeeCreate, EmployeeOut, EmployeeUpdate
from app.security.permissions import normalize_permissions
from app.services.logging import log_action

router = APIRouter()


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