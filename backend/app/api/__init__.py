from fastapi import APIRouter

from app.api import departments, employees, tasks, providers, dashboard, system, jobs


api_router = APIRouter()
api_router.include_router(departments.router, prefix="/departments", tags=["Abteilungen"])
api_router.include_router(employees.router, prefix="/employees", tags=["Mitarbeiter"])
api_router.include_router(tasks.router, prefix="/tasks", tags=["Aufgaben"])
api_router.include_router(providers.router, prefix="/providers", tags=["KI-Provider"])
api_router.include_router(dashboard.router, prefix="/dashboard", tags=["Dashboard"])
api_router.include_router(system.router, prefix="/system", tags=["System"])
api_router.include_router(jobs.router, prefix="/jobs", tags=["Jobs"])