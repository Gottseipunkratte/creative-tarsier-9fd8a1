from __future__ import annotations

import hashlib
import hmac
import os
import secrets
from typing import Annotated

from fastapi import Depends, Header, HTTPException
from sqlalchemy.orm import Session

from app.config import get_settings
from app.db.session import get_db
from app.models.entities import SystemSetting


def _hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def ensure_server_auth_token(db: Session) -> str | None:
    """Gibt Klartext-Token nur bei Neu-Erzeugung zurück (für Setup)."""
    settings = get_settings()
    env_token = os.environ.get("FIRMA_AUTH_TOKEN") or getattr(settings, "auth_token", "")
    row = db.get(SystemSetting, "server_auth_token_hash")
    if env_token:
        token_hash = _hash_token(env_token)
        if row is None:
            db.add(SystemSetting(key="server_auth_token_hash", value=token_hash))
        else:
            row.value = token_hash
        enabled = db.get(SystemSetting, "server_auth_enabled")
        if enabled is None:
            db.add(SystemSetting(key="server_auth_enabled", value=True))
        else:
            enabled.value = True
        db.commit()
        return None
    enabled = db.get(SystemSetting, "server_auth_enabled")
    if enabled is None:
        db.add(SystemSetting(key="server_auth_enabled", value=False))
        db.commit()
        return None
    if not bool(enabled.value):
        return None
    if row is None:
        token = secrets.token_urlsafe(24)
        db.add(SystemSetting(key="server_auth_token_hash", value=_hash_token(token)))
        db.commit()
        return token
    return None


def auth_enabled(db: Session) -> bool:
    row = db.get(SystemSetting, "server_auth_enabled")
    return bool(row.value) if row is not None else False


def require_auth(
    db: Annotated[Session, Depends(get_db)],
    authorization: Annotated[str | None, Header()] = None,
    x_firma_token: Annotated[str | None, Header(alias="X-Firma-Token")] = None,
) -> None:
    if not auth_enabled(db):
        return
    token = None
    if authorization and authorization.lower().startswith("bearer "):
        token = authorization.split(" ", 1)[1].strip()
    elif x_firma_token:
        token = x_firma_token.strip()
    if not token:
        raise HTTPException(status_code=401, detail="Auth-Token erforderlich")
    row = db.get(SystemSetting, "server_auth_token_hash")
    if row is None or not hmac.compare_digest(_hash_token(token), str(row.value)):
        raise HTTPException(status_code=403, detail="Ungültiger Auth-Token")