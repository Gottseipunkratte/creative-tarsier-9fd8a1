"""Ausführung freigegebener externer Aktionen – nur wenn Kanal konfiguriert ist."""

from __future__ import annotations

import json
import smtplib
from email.message import EmailMessage
from typing import Any

import httpx
from sqlalchemy.orm import Session

from app.models.entities import SystemSetting


def _setting(db: Session, key: str, default: Any = None) -> Any:
    row = db.get(SystemSetting, key)
    return row.value if row is not None else default


def publish_webhook(db: Session, *, url: str, content: str) -> dict[str, Any]:
    """POST an konfigurierbare Webhook-URL (oder die Ziel-URL wenn outbound_webhook_mode=target)."""
    mode = str(_setting(db, "outbound_webhook_mode", "target") or "target")
    configured = _setting(db, "outbound_webhook_url")
    target = str(configured) if mode == "fixed" and configured else url
    if not target:
        return {
            "published": False,
            "reason": "not_configured",
            "note": "Kein Webhook konfiguriert (Setting outbound_webhook_url / Ziel-URL).",
        }
    try:
        with httpx.Client(timeout=15.0) as client:
            response = client.post(
                target,
                json={"content": content, "source": "virtuelle-ki-firma"},
                headers={"Content-Type": "application/json"},
            )
        return {
            "published": response.status_code < 400,
            "status_code": response.status_code,
            "target": target,
            "bytes": len(content),
        }
    except httpx.HTTPError as exc:
        return {"published": False, "error": str(exc), "target": target}


def send_external_message(db: Session, *, to: str, body: str, subject: str = "Nachricht") -> dict[str, Any]:
    """SMTP wenn konfiguriert, sonst Webhook-Fallback."""
    smtp_host = _setting(db, "outbound_smtp_host")
    if smtp_host:
        port = int(_setting(db, "outbound_smtp_port", 587) or 587)
        user = _setting(db, "outbound_smtp_user") or ""
        password = _setting(db, "outbound_smtp_password") or ""
        mail_from = _setting(db, "outbound_smtp_from") or user or "noreply@firma.local"
        use_tls = bool(_setting(db, "outbound_smtp_tls", True))
        msg = EmailMessage()
        msg["Subject"] = subject
        msg["From"] = str(mail_from)
        msg["To"] = to
        msg.set_content(body)
        try:
            with smtplib.SMTP(str(smtp_host), port, timeout=20) as smtp:
                if use_tls:
                    smtp.starttls()
                if user:
                    smtp.login(str(user), str(password))
                smtp.send_message(msg)
            return {"sent": True, "channel": "smtp", "to": to}
        except Exception as exc:  # noqa: BLE001
            return {"sent": False, "channel": "smtp", "error": str(exc), "to": to}

    webhook = _setting(db, "outbound_message_webhook_url") or _setting(db, "outbound_webhook_url")
    if webhook:
        try:
            with httpx.Client(timeout=15.0) as client:
                response = client.post(
                    str(webhook),
                    json={"to": to, "body": body, "subject": subject},
                )
            return {
                "sent": response.status_code < 400,
                "channel": "webhook",
                "status_code": response.status_code,
                "to": to,
            }
        except httpx.HTTPError as exc:
            return {"sent": False, "channel": "webhook", "error": str(exc), "to": to}

    return {
        "sent": False,
        "reason": "not_configured",
        "to": to,
        "preview": body[:200],
        "note": "Kein SMTP/Webhook konfiguriert – Freigabe ok, Versand nicht möglich.",
    }


def record_billing_spend(db: Session, *, amount_usd: float, reason: str) -> dict[str, Any]:
    """Lokales Ledger für freigegebene Kosten – kein Payment-Provider."""
    from app.models.entities import CostRecord

    row = CostRecord(
        model_name="billing.spend",
        prompt_tokens=0,
        completion_tokens=0,
        real_cost_usd=float(amount_usd),
        virtual_cost=0.0,
    )
    db.add(row)
    # Markierung in Settings-Log
    history = _setting(db, "billing_spend_log") or []
    if not isinstance(history, list):
        history = []
    history.append({"amount_usd": amount_usd, "reason": reason})
    setting = db.get(SystemSetting, "billing_spend_log")
    if setting is None:
        db.add(SystemSetting(key="billing_spend_log", value=history[-50:]))
    else:
        setting.value = history[-50:]
    db.commit()
    return {
        "charged": True,
        "channel": "local_ledger",
        "amount_usd": amount_usd,
        "reason": reason,
        "note": "Als echte API-Kosten im lokalen Ledger erfasst – kein externes Payment.",
    }


def outbound_status(db: Session) -> dict[str, Any]:
    return {
        "webhook_configured": bool(_setting(db, "outbound_webhook_url")),
        "message_webhook_configured": bool(
            _setting(db, "outbound_message_webhook_url") or _setting(db, "outbound_webhook_url")
        ),
        "smtp_configured": bool(_setting(db, "outbound_smtp_host")),
        "billing": "local_ledger_only",
        "note": "Mehrbenutzer-RBAC entfällt; ein Geschäftsführer mit optionalem Server-Auth-Token.",
    }
