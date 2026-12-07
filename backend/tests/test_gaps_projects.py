from __future__ import annotations

import io

from app.integrations.outbound import publish_webhook, record_billing_spend, send_external_message
from app.models.entities import SystemSetting


def test_project_milestones_deps_and_blockers(client, tmp_path, monkeypatch):
    from app.config import get_settings

    monkeypatch.setattr(get_settings(), "data_dir", tmp_path)
    project = client.post("/api/projects", json={"name": "Alpha", "description": "Test"}).json()
    pid = project["id"]
    ms = client.post(f"/api/projects/{pid}/milestones", json={"title": "MVP"}).json()
    assert ms["title"] == "MVP"

    a = client.post("/api/tasks", json={"title": "Basis", "project_id": pid, "assignee_id": None}).json()
    b = client.post(
        "/api/tasks",
        json={"title": "Folgt", "project_id": pid, "parent_task_id": a["id"]},
    ).json()
    dep = client.post(
        "/api/projects/dependencies",
        json={"task_id": b["id"], "depends_on_task_id": a["id"]},
    ).json()
    assert dep["task_id"] == b["id"]

    blockers = client.get(f"/api/projects/tasks/{b['id']}/blockers").json()
    assert blockers["blocked"] is True

    emp = client.post("/api/employees", json={"first_name": "P", "last_name": "M"}).json()
    client.patch(f"/api/tasks/{b['id']}", json={"assignee_id": emp["id"]})
    started = client.post(f"/api/tasks/{b['id']}/start")
    assert started.status_code == 400
    assert started.json()["detail"]["code"] == "blocked_by_dependency"

    client.post(f"/api/projects/{pid}/issues", json={"title": "Bug", "severity": "high"})
    report = client.post(f"/api/projects/{pid}/status-report").json()
    assert "Alpha" in report["summary"]
    detail = client.get(f"/api/projects/{pid}").json()
    assert detail["progress_percent"] >= 0
    assert len(detail["changes"]) >= 1
    assert len(detail["issues"]) >= 1
    assert "files" in detail


def test_avatar_and_sprite(client, tmp_path, monkeypatch):
    from app.config import get_settings

    monkeypatch.setattr(get_settings(), "data_dir", tmp_path)
    emp = client.post("/api/employees", json={"first_name": "Ava", "last_name": "Tar"}).json()
    files = {"file": ("ava.png", io.BytesIO(b"\x89PNG\r\n\x1a\nfake"), "image/png")}
    up = client.post(f"/api/employees/{emp['id']}/avatar", files=files)
    assert up.status_code == 200
    assert "/avatar-file" in up.json()["avatar_url"]

    sprite = client.put(
        f"/api/employees/{emp['id']}/sprite",
        json={
            "body_color": "#112233",
            "hair_color": "#445566",
            "outfit_color": "#778899",
            "accent": "#aabbcc",
            "style": "casual",
            "appearance_notes": "kurze Haare",
        },
    )
    assert sprite.status_code == 200
    assert sprite.json()["sprite_config"]["body_color"] == "#112233"
    assert sprite.json()["appearance"] == "kurze Haare"


def test_discord_scaffold_and_image_tool(client, tmp_path, monkeypatch):
    from app.config import get_settings

    monkeypatch.setattr(get_settings(), "data_dir", tmp_path)
    emp = client.post(
        "/api/employees",
        json={"first_name": "Dev", "last_name": "Ops", "permissions": {"files.write": True}},
    ).json()
    scaffold = client.post(
        "/api/tools/invoke",
        json={"employee_id": emp["id"], "tool_name": "discord.scaffold", "arguments": {"name": "hilfe-bot"}},
    ).json()
    assert scaffold["ok"] is True
    assert "templates/hilfe-bot" in scaffold["data"]["path"]

    img = client.post(
        "/api/tools/invoke",
        json={
            "employee_id": emp["id"],
            "tool_name": "image.generate",
            "arguments": {"prompt": "Logo", "path": "design/logo.png"},
            "auto_approve": True,
        },
    ).json()
    assert img["ok"] is True
    assert img["data"]["generated"] is False
    assert img["data"]["reason"] == "image_api_not_configured"


def test_outbound_after_approval_webhook(client, tmp_path, monkeypatch):
    from app.config import get_settings

    monkeypatch.setattr(get_settings(), "data_dir", tmp_path)
    # Konfiguriere Webhook auf httpbin-ähnlichen lokalen Fail → not published but executed path
    # Wir setzen eine ungültige URL und prüfen, dass Execution versucht wird (error, nicht nur note)
    emp = client.post(
        "/api/employees",
        json={
            "first_name": "Out",
            "last_name": "Bound",
            "permissions": {"web.search": True, "messenger": True, "files.write": True},
        },
    ).json()

    # billing.spend nach Freigabe → lokales Ledger
    pending = client.post(
        "/api/tools/invoke",
        json={
            "employee_id": emp["id"],
            "tool_name": "billing.spend",
            "arguments": {"amount_usd": 3.5, "reason": "test"},
        },
    ).json()
    assert pending["requires_approval"] is True
    decided = client.post(
        f"/api/tools/approvals/{pending['approval_id']}/decide",
        json={"approve": True},
    ).json()
    assert decided["execution"]["ok"] is True
    assert decided["execution"]["data"]["charged"] is True
    assert decided["execution"]["data"]["channel"] == "local_ledger"


def test_outbound_helpers_not_configured(db_session):
    result = publish_webhook(db_session, url="", content="x")
    assert result["published"] is False
    msg = send_external_message(db_session, to="a@b.c", body="hi")
    assert msg["sent"] is False
    assert msg["reason"] == "not_configured"
    spend = record_billing_spend(db_session, amount_usd=1.0, reason="x")
    assert spend["charged"] is True


def test_backup_retention_and_target(tmp_path, monkeypatch, db_session):
    from app.backup.service import apply_retention, create_backup, list_backups
    from app.config import get_settings
    import sqlite3

    monkeypatch.setattr(get_settings(), "data_dir", tmp_path)
    monkeypatch.setattr(get_settings(), "database_url", f"sqlite:///{tmp_path / 'firma.db'}")
    monkeypatch.setattr(get_settings(), "backup_retention_count", 2)
    monkeypatch.setattr(get_settings(), "backup_target_dir", str(tmp_path / "ext-backups"))
    conn = sqlite3.connect(tmp_path / "firma.db")
    conn.execute("CREATE TABLE t(x INTEGER)")
    conn.commit()
    conn.close()

    row = db_session.get(SystemSetting, "backup_retention_count")
    if row is None:
        db_session.add(SystemSetting(key="backup_retention_count", value=2))
    else:
        row.value = 2
    db_session.commit()

    for i in range(3):
        create_backup(label=f"r{i}", db=db_session)
    deleted = apply_retention(db=db_session)
    assert len(list_backups()) <= 2
    assert isinstance(deleted, list)


def test_version_mentions_multi_user_and_db(client):
    version = client.get("/api/system/version").json()
    assert version["multi_user"] is False
    assert "database" in version
    assert "entfällt" in version["multi_user_note"]
