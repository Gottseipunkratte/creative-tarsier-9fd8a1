from __future__ import annotations

import asyncio
import hashlib
import hmac
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from app.agents.runtime import runtime
from app.api import api_router
from app.automation.scheduler import scheduler
from app.brain.service import ensure_fts
from app.config import get_settings
from app.db.session import SessionLocal, get_session_factory, init_db
from app.models.entities import SystemSetting
from app.security.auth import ensure_server_auth_token
from app.seed import seed_defaults
from app.websocket.hub import hub


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    settings.data_dir.mkdir(parents=True, exist_ok=True)
    (settings.data_dir / "workspaces").mkdir(parents=True, exist_ok=True)
    (settings.data_dir / "voice").mkdir(parents=True, exist_ok=True)
    init_db()
    db = SessionLocal()
    try:
        seed_defaults(db)
        ensure_fts(db)
        ensure_server_auth_token(db)
        from app.backup.service import maybe_auto_backup

        maybe_auto_backup(db)
    finally:
        db.close()
    hub.set_loop(asyncio.get_running_loop())
    await runtime.start()
    await scheduler.start()
    yield
    await scheduler.stop()
    await runtime.stop()


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(title=settings.app_name, lifespan=lifespan)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.middleware("http")
    async def optional_auth_middleware(request: Request, call_next):  # noqa: ANN001
        path = request.url.path
        if (
            path in {"/health", "/api/system/version"}
            or path.startswith("/api/system/auth")
            or not path.startswith("/api")
        ):
            return await call_next(request)
        db = get_session_factory()()
        try:
            enabled_row = db.get(SystemSetting, "server_auth_enabled")
            if enabled_row is None or not bool(enabled_row.value):
                return await call_next(request)
            auth = request.headers.get("authorization") or ""
            token = None
            if auth.lower().startswith("bearer "):
                token = auth.split(" ", 1)[1].strip()
            if not token:
                token = request.headers.get("x-firma-token")
            hash_row = db.get(SystemSetting, "server_auth_token_hash")
            if not token or hash_row is None:
                return JSONResponse({"detail": "Auth-Token erforderlich"}, status_code=401)
            digest = hashlib.sha256(token.encode("utf-8")).hexdigest()
            if not hmac.compare_digest(digest, str(hash_row.value)):
                return JSONResponse({"detail": "Ungültiger Auth-Token"}, status_code=403)
            return await call_next(request)
        finally:
            db.close()

    app.include_router(api_router, prefix=settings.api_prefix)

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok", "app": settings.app_name}

    @app.websocket("/ws")
    async def websocket_endpoint(websocket: WebSocket) -> None:
        await hub.connect(websocket)
        try:
            await websocket.send_json({"type": "connected", "payload": {"message": "verbunden"}})
            while True:
                await websocket.receive_text()
        except WebSocketDisconnect:
            hub.disconnect(websocket)
        except Exception:
            hub.disconnect(websocket)

    static_dir = Path(__file__).resolve().parent / "static"
    index_html = static_dir / "index.html"
    assets_dir = static_dir / "assets"
    if index_html.is_file():
        if assets_dir.is_dir():
            app.mount("/assets", StaticFiles(directory=assets_dir), name="assets")

        @app.get("/{full_path:path}")
        def spa_fallback(full_path: str) -> FileResponse:
            candidate = static_dir / full_path
            if full_path and candidate.is_file():
                return FileResponse(candidate)
            return FileResponse(index_html)

    return app


app = create_app()