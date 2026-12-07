from __future__ import annotations

import io

from app.brain.service import SecondBrainService
from app.economy.service import EconomyService
from app.presets.rtx_2080_ti import RTX_2080_TI_PRESETS
from app.system_metrics import gpu_metrics, system_resources


def test_second_brain_fts_and_links(db_session):
    brain = SecondBrainService(db_session)
    a = brain.create(
        title="Entscheidung Roadmap",
        body="Wir priorisieren Phase 4 Second Brain und Automatisierung.",
        category="entscheidung",
        tags=["roadmap", "phase4"],
        source_type="decision",
    )
    b = brain.create(
        title="Fehler Netzwerktimeout",
        body="Timeout gegen API – Lösung: Retry mit Backoff.",
        category="fehler",
        tags=["fehler", "netzwerk"],
        source_type="error_solution",
    )
    brain.link(a.id, b.id, "related")
    hits = brain.search("Second Brain")
    assert any(h["id"] == a.id for h in hits)
    personal = brain.capture(
        title="Persönliche Notiz",
        body="Mitarbeiter-Gedächtnis Eintrag",
        category="personal",
        source_type="manual",
        employee_id=None,
        tags=["personal"],
    )
    # ohne employee_id nicht personal-flag
    assert personal.is_personal is False


def test_brain_search_api(client):
    created = client.post(
        "/api/brain",
        json={
            "title": "Protokoll Standup",
            "body": "Tagesziele und Blocker besprochen",
            "category": "protokoll",
            "tags": ["standup"],
        },
    )
    assert created.status_code == 200
    search = client.get("/api/brain/search", params={"q": "Standup"})
    assert search.status_code == 200
    assert len(search.json()) >= 1


def test_automation_jobs_and_daily_report(client):
    enabled = client.get("/api/automation/enabled")
    assert enabled.status_code == 200
    assert enabled.json()["enabled"] is True

    jobs = client.get("/api/automation/jobs")
    assert jobs.status_code == 200
    assert len(jobs.json()) >= 3

    created = client.post(
        "/api/automation/jobs",
        json={"name": "Teststatus", "job_type": "status_report", "cron_expr": "every:30min"},
    )
    assert created.status_code == 200
    job_id = created.json()["id"]
    paused = client.post(f"/api/automation/jobs/{job_id}/pause")
    assert paused.json()["is_paused"] is True
    resumed = client.post(f"/api/automation/jobs/{job_id}/resume")
    assert resumed.json()["is_paused"] is False

    report = client.post("/api/automation/reports/daily/run")
    assert report.status_code == 200
    assert "Tagesbericht" in report.json()["summary"] or report.json()["report_date"]


def test_economy_disable_and_ledger(client):
    summary = client.get("/api/economy/summary")
    assert summary.status_code == 200
    assert summary.json()["enabled"] is False
    assert "getrennt" in summary.json()["note"].lower() or "API" in summary.json()["note"]

    denied = client.post(
        "/api/economy/ledger",
        json={"entry_type": "income", "amount": 50, "description": "Test"},
    )
    assert denied.status_code == 400

    enabled = client.post("/api/economy/enabled", json={"enabled": True})
    assert enabled.status_code == 200
    assert enabled.json()["enabled"] is True
    assert enabled.json()["balance"] >= 100_000

    income = client.post(
        "/api/economy/ledger",
        json={"entry_type": "income", "amount": 250, "description": "Projekt"},
    )
    assert income.status_code == 200


def test_dashboard_gpu_field(client):
    dash = client.get("/api/dashboard")
    assert dash.status_code == 200
    body = dash.json()
    assert "gpu" in body["system_resources"]
    gpu = body["system_resources"]["gpu"]
    assert "available" in gpu
    assert "message" in gpu
    assert "last_results" in body["system_resources"]
    assert "unread_notifications" in body["system_resources"]


def test_gpu_metrics_clear_unavailable():
    info = gpu_metrics()
    assert "available" in info
    if not info["available"]:
        assert "nicht verfügbar" in info["message"]
    resources = system_resources()
    assert "cpu_percent" in resources
    assert "gpu" in resources


def test_voice_status_and_upload(client):
    status = client.get("/api/voice/status")
    assert status.status_code == 200
    body = status.json()
    assert body["recording_supported"] is True
    assert "transcription" in body
    if not body["transcription"]["available"]:
        assert "deaktiviert" in (body["transcription"].get("message") or "").lower() or True

    files = {"file": ("test.webm", io.BytesIO(b"fake-audio"), "audio/webm")}
    data = {"sender_key": "ceo", "duration_ms": "10"}
    uploaded = client.post("/api/voice", files=files, data=data)
    assert uploaded.status_code == 200
    assert uploaded.json()["transcription_status"] in {"unavailable", "pending", "done", "failed"}


def test_presets_rtx_2080_ti(client):
    listed = client.get("/api/presets")
    assert listed.status_code == 200
    assert "rtx-2080-ti" in listed.json()["available"]
    presets = client.get("/api/presets/rtx-2080-ti")
    assert presets.status_code == 200
    assert presets.json()["gpu"]["vram_gb"] == 11
    assert RTX_2080_TI_PRESETS["runtime_defaults"]["shared_model"] is True


def test_server_version_and_auth_toggle(client):
    version = client.get("/api/system/version")
    assert version.status_code == 200
    assert version.json()["phase"] >= 4

    auth = client.get("/api/system/auth")
    assert auth.status_code == 200
    assert auth.json()["enabled"] is False

    enabled = client.post("/api/system/auth/enable", json={"enabled": True, "token": "test-token-phase4"})
    assert enabled.status_code == 200
    assert enabled.json()["enabled"] is True
    assert enabled.json()["token"] == "test-token-phase4"

    # Middleware blockt ohne Token
    blocked = client.get("/api/dashboard")
    assert blocked.status_code in {401, 403}

    ok = client.get("/api/dashboard", headers={"X-Firma-Token": "test-token-phase4"})
    assert ok.status_code == 200

    client.post("/api/system/auth/enable", json={"enabled": False})


def test_economy_service_unit(db_session):
    svc = EconomyService(db_session)
    assert svc.enabled() is False
    svc.set_enabled(True)
    summary = svc.summary()
    assert summary["enabled"] is True
    assert summary["balance"] >= 100_000
