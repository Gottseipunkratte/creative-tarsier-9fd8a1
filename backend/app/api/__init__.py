from fastapi import APIRouter

from app.api import (
    departments,
    employees,
    tasks,
    providers,
    dashboard,
    system,
    jobs,
    tools,
    messenger,
    mcp,
    files,
    office,
    meetings,
    brain,
    automation,
    economy,
    notifications,
    voice,
    presets,
    backup,
    projects,
)


api_router = APIRouter()
api_router.include_router(departments.router, prefix="/departments", tags=["Abteilungen"])
api_router.include_router(employees.router, prefix="/employees", tags=["Mitarbeiter"])
api_router.include_router(tasks.router, prefix="/tasks", tags=["Aufgaben"])
api_router.include_router(projects.router, prefix="/projects", tags=["Projekte"])
api_router.include_router(providers.router, prefix="/providers", tags=["KI-Provider"])
api_router.include_router(dashboard.router, prefix="/dashboard", tags=["Dashboard"])
api_router.include_router(system.router, prefix="/system", tags=["System"])
api_router.include_router(jobs.router, prefix="/jobs", tags=["Jobs"])
api_router.include_router(tools.router, prefix="/tools", tags=["Werkzeuge"])
api_router.include_router(messenger.router, prefix="/messenger", tags=["Messenger"])
api_router.include_router(mcp.router, prefix="/mcp", tags=["MCP"])
api_router.include_router(files.router, prefix="/files", tags=["Dateien"])
api_router.include_router(office.router, prefix="/office", tags=["Büro"])
api_router.include_router(meetings.router, prefix="/meetings", tags=["Besprechungen"])
api_router.include_router(brain.router, prefix="/brain", tags=["Second Brain"])
api_router.include_router(automation.router, prefix="/automation", tags=["Automatisierung"])
api_router.include_router(economy.router, prefix="/economy", tags=["Virtuelle Wirtschaft"])
api_router.include_router(notifications.router, prefix="/notifications", tags=["Benachrichtigungen"])
api_router.include_router(voice.router, prefix="/voice", tags=["Sprachnachrichten"])
api_router.include_router(presets.router, prefix="/presets", tags=["Modell-Presets"])
api_router.include_router(backup.router, prefix="/backup", tags=["Backup"])