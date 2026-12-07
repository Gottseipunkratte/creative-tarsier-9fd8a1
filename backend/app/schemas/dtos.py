from __future__ import annotations

from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, ConfigDict, Field

from app.models.enums import TaskPriority, TaskStatus, WorkStatus


class ORMModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


# --- Departments ---


class DepartmentCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    description: str = ""


class DepartmentUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=120)
    description: Optional[str] = None


class DepartmentOut(ORMModel):
    id: int
    name: str
    description: str
    created_at: datetime
    updated_at: datetime


# --- Providers ---


class ProviderCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    provider_type: str
    base_url: Optional[str] = None
    api_key: Optional[str] = None
    is_enabled: bool = True
    settings: dict[str, Any] = Field(default_factory=dict)


class ProviderUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=120)
    provider_type: Optional[str] = None
    base_url: Optional[str] = None
    api_key: Optional[str] = None
    is_enabled: Optional[bool] = None
    settings: Optional[dict[str, Any]] = None
    clear_api_key: bool = False


class ProviderOut(ORMModel):
    id: int
    name: str
    provider_type: str
    base_url: Optional[str]
    is_enabled: bool
    has_api_key: bool = False
    settings: dict[str, Any]
    created_at: datetime
    updated_at: datetime


# --- Employees ---


class EmployeeCreate(BaseModel):
    first_name: str
    last_name: str
    gender: str = "divers"
    appearance: str = ""
    avatar_url: Optional[str] = None
    sprite_config: dict[str, Any] = Field(default_factory=dict)
    personality: str = ""
    position: str = ""
    department_id: Optional[int] = None
    skills: list[Any] = Field(default_factory=list)
    specializations: list[Any] = Field(default_factory=list)
    experience_years: int = 0
    virtual_salary: float = 0.0
    work_hours: dict[str, Any] = Field(default_factory=dict)
    system_prompt: str = ""
    memory: list[Any] = Field(default_factory=list)
    provider_id: Optional[int] = None
    model_name: Optional[str] = None
    permissions: dict[str, Any] = Field(default_factory=dict)
    is_active: bool = True


class EmployeeUpdate(BaseModel):
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    gender: Optional[str] = None
    appearance: Optional[str] = None
    avatar_url: Optional[str] = None
    sprite_config: Optional[dict[str, Any]] = None
    personality: Optional[str] = None
    position: Optional[str] = None
    department_id: Optional[int] = None
    skills: Optional[list[Any]] = None
    specializations: Optional[list[Any]] = None
    experience_years: Optional[int] = None
    virtual_salary: Optional[float] = None
    work_hours: Optional[dict[str, Any]] = None
    system_prompt: Optional[str] = None
    memory: Optional[list[Any]] = None
    provider_id: Optional[int] = None
    model_name: Optional[str] = None
    permissions: Optional[dict[str, Any]] = None
    work_status: Optional[WorkStatus] = None
    is_active: Optional[bool] = None


class EmployeeOut(ORMModel):
    id: int
    first_name: str
    last_name: str
    gender: str
    appearance: str
    avatar_url: Optional[str]
    sprite_config: dict[str, Any] = Field(default_factory=dict)
    personality: str
    position: str
    department_id: Optional[int]
    skills: list[Any]
    specializations: list[Any]
    experience_years: int
    virtual_salary: float
    work_hours: dict[str, Any]
    system_prompt: str
    memory: list[Any]
    provider_id: Optional[int]
    model_name: Optional[str]
    permissions: dict[str, Any]
    work_status: str
    is_active: bool
    created_at: datetime
    updated_at: datetime


# --- Tasks ---


class TaskCreate(BaseModel):
    title: str
    description: str = ""
    status: TaskStatus = TaskStatus.OFFEN
    priority: TaskPriority = TaskPriority.MEDIUM
    department_id: Optional[int] = None
    assignee_id: Optional[int] = None
    project_id: Optional[int] = None
    parent_task_id: Optional[int] = None
    milestone_id: Optional[int] = None
    deadline: Optional[datetime] = None
    progress_percent: float = 0.0
    tags: list[Any] = Field(default_factory=list)
    start_work: bool = False


class TaskUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    status: Optional[TaskStatus] = None
    priority: Optional[TaskPriority] = None
    department_id: Optional[int] = None
    assignee_id: Optional[int] = None
    project_id: Optional[int] = None
    parent_task_id: Optional[int] = None
    milestone_id: Optional[int] = None
    deadline: Optional[datetime] = None
    progress_percent: Optional[float] = None
    tags: Optional[list[Any]] = None
    result_summary: Optional[str] = None
    start_work: bool = False


class TaskOut(ORMModel):
    id: int
    title: str
    description: str
    status: str
    priority: str
    department_id: Optional[int]
    assignee_id: Optional[int]
    project_id: Optional[int]
    parent_task_id: Optional[int]
    milestone_id: Optional[int] = None
    deadline: Optional[datetime] = None
    progress_percent: float = 0.0
    tags: list[Any]
    result_summary: Optional[str]
    created_at: datetime
    updated_at: datetime
    completed_at: Optional[datetime]


# --- Jobs / Costs / Logs / Dashboard ---


class AgentJobOut(ORMModel):
    id: int
    employee_id: int
    task_id: int
    status: str
    attempts: int
    max_attempts: int
    last_error: Optional[str]
    result: Optional[dict[str, Any]]
    created_at: datetime
    started_at: Optional[datetime]
    finished_at: Optional[datetime]


class CostRecordOut(ORMModel):
    id: int
    employee_id: Optional[int]
    task_id: Optional[int]
    provider_id: Optional[int]
    model_name: str
    prompt_tokens: int
    completion_tokens: int
    real_cost_usd: float
    virtual_cost: float
    created_at: datetime


class ActionLogOut(ORMModel):
    id: int
    actor_type: str
    actor_id: Optional[str]
    action: str
    details: dict[str, Any]
    created_at: datetime


class EmergencyStopOut(BaseModel):
    active: bool


class EmergencyStopIn(BaseModel):
    active: bool


class DashboardOut(BaseModel):
    employee_count: int
    active_employees: int
    working_employees: int
    open_tasks: int
    completed_tasks: int
    failed_tasks: int
    queued_jobs: int
    running_jobs: int
    real_cost_usd_today: float
    virtual_cost_today: float
    tokens_today: int
    emergency_stop: bool
    providers_configured: int
    providers_enabled: int
    system_resources: dict[str, Any]


class ProviderTestResult(BaseModel):
    ok: bool
    message: str
    models: list[str] = Field(default_factory=list)


class ErrorOut(BaseModel):
    code: str
    message: str