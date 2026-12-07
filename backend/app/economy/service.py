from __future__ import annotations

from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.entities import Employee, SystemSetting
from app.models.phase4 import EconomyLedger
from app.services.logging import log_action


class EconomyService:
    def __init__(self, db: Session) -> None:
        self.db = db

    def enabled(self) -> bool:
        row = self.db.get(SystemSetting, "virtual_economy_enabled")
        return bool(row.value) if row is not None else False

    def set_enabled(self, value: bool) -> bool:
        row = self.db.get(SystemSetting, "virtual_economy_enabled")
        if row is None:
            row = SystemSetting(key="virtual_economy_enabled", value=value)
            self.db.add(row)
        else:
            row.value = value
        self.db.commit()
        log_action(self.db, action="economy.enabled_changed", details={"enabled": value})
        return value

    def ensure_defaults(self) -> None:
        defaults = {
            "economy_start_capital": 100_000.0,
            "economy_company_level": 1,
            "economy_satisfaction": 0.75,
        }
        for key, value in defaults.items():
            if self.db.get(SystemSetting, key) is None:
                self.db.add(SystemSetting(key=key, value=value))
        capital = self.db.scalar(
            select(func.count(EconomyLedger.id)).where(EconomyLedger.entry_type == "capital")
        )
        if not capital and self.enabled():
            start = self.db.get(SystemSetting, "economy_start_capital")
            amount = float(start.value) if start else 100_000.0
            self.db.add(
                EconomyLedger(
                    entry_type="capital",
                    amount=amount,
                    description="Startkapital",
                )
            )
        self.db.commit()

    def add_entry(
        self,
        *,
        entry_type: str,
        amount: float,
        description: str = "",
        department_id: int | None = None,
        employee_id: int | None = None,
    ) -> EconomyLedger:
        if not self.enabled():
            raise ValueError("Virtuelle Wirtschaft ist deaktiviert")
        entry = EconomyLedger(
            entry_type=entry_type,
            amount=amount,
            description=description,
            department_id=department_id,
            employee_id=employee_id,
        )
        self.db.add(entry)
        self.db.commit()
        self.db.refresh(entry)
        return entry

    def pay_salaries(self) -> list[int]:
        if not self.enabled():
            return []
        ids = []
        for emp in self.db.scalars(select(Employee).where(Employee.is_active.is_(True))).all():
            salary = float(emp.virtual_salary or 0)
            if salary <= 0:
                continue
            entry = self.add_entry(
                entry_type="salary",
                amount=-salary,
                description=f"Gehalt {emp.first_name} {emp.last_name}",
                employee_id=emp.id,
                department_id=emp.department_id,
            )
            ids.append(entry.id)
        return ids

    def summary(self) -> dict[str, Any]:
        self.ensure_defaults()
        balance = self.db.scalar(select(func.coalesce(func.sum(EconomyLedger.amount), 0.0))) or 0.0
        level = self.db.get(SystemSetting, "economy_company_level")
        satisfaction = self.db.get(SystemSetting, "economy_satisfaction")
        by_type = dict(
            self.db.execute(
                select(EconomyLedger.entry_type, func.coalesce(func.sum(EconomyLedger.amount), 0.0)).group_by(
                    EconomyLedger.entry_type
                )
            ).all()
        )
        return {
            "enabled": self.enabled(),
            "balance": float(balance),
            "company_level": int(level.value) if level else 1,
            "satisfaction": float(satisfaction.value) if satisfaction else 0.75,
            "by_type": {k: float(v) for k, v in by_type.items()},
            "note": "Virtuelle Wirtschaft – klar getrennt von echten KI-API-Kosten",
        }