"""Phase-2-Tests: Tools, Sandbox, Freigaben, Docs, Kollaboration, Messenger."""

from __future__ import annotations

import time
from pathlib import Path

from app.sandbox.executor import resolve_safe_path, run_in_sandbox, workspace_root


def _employee_with_perms(client, perms: dict, **extra):
    body = {
        "first_name": "Tina",
        "last_name": "Tool",
        "position": "Entwicklerin",
        "permissions": perms,
        **extra,
    }
    return client.post("/api/employees", json=body).json()


def test_workspace_and_file_tools(client, tmp_path, monkeypatch):
    from app.config import get_settings

    settings = get_settings()
    monkeypatch.setattr(settings, "data_dir", tmp_path)

    emp = _employee_with_perms(
        client,
        {"files.read": True, "files.write": True, "code.execute": True, "git": True},
    )
    write = client.post(
        "/api/tools/invoke",
        json={
            "employee_id": emp["id"],
            "tool_name": "files.write",
            "arguments": {"path": "notes/hello.txt", "content": "Hallo Phase 2"},
        },
    )
    assert write.status_code == 200
    assert write.json()["ok"] is True

    listed = client.get(f"/api/files/workspaces/{emp['id']}", params={"path": "notes"})
    assert listed.status_code == 200
    assert any(e["name"] == "hello.txt" for e in listed.json()["entries"])

    read = client.get(f"/api/files/workspaces/{emp['id']}/read", params={"path": "notes/hello.txt"})
    assert read.json()["content"] == "Hallo Phase 2"


def test_dangerous_tool_requires_approval(client, tmp_path, monkeypatch):
    from app.config import get_settings

    monkeypatch.setattr(get_settings(), "data_dir", tmp_path)
    emp = _employee_with_perms(client, {"files.read": True, "files.write": True, "code.execute": True})
    client.post(
        "/api/tools/invoke",
        json={
            "employee_id": emp["id"],
            "tool_name": "files.write",
            "arguments": {"path": "delme.txt", "content": "x"},
        },
    )
    result = client.post(
        "/api/tools/invoke",
        json={
            "employee_id": emp["id"],
            "tool_name": "files.delete",
            "arguments": {"path": "delme.txt"},
        },
    ).json()
    assert result["requires_approval"] is True
    approval_id = result["approval_id"]

    pending = client.get("/api/tools/approvals").json()
    assert any(a["id"] == approval_id for a in pending)

    decided = client.post(
        f"/api/tools/approvals/{approval_id}/decide",
        json={"approve": True, "note": "ok"},
    ).json()
    assert decided["approval_status"] == "approved"
    assert decided["execution"]["ok"] is True


def test_docs_generation(client, tmp_path, monkeypatch):
    from app.config import get_settings

    monkeypatch.setattr(get_settings(), "data_dir", tmp_path)
    emp = _employee_with_perms(client, {"files.write": True, "files.read": True})
    for tool, path in [
        ("docs.pdf", "out/a.pdf"),
        ("docs.docx", "out/a.docx"),
        ("docs.xlsx", "out/a.xlsx"),
        ("docs.pptx", "out/a.pptx"),
    ]:
        res = client.post(
            "/api/tools/invoke",
            json={
                "employee_id": emp["id"],
                "tool_name": tool,
                "arguments": {"path": path, "title": "Test", "content": "Inhalt", "paragraphs": ["A"]},
            },
        )
        assert res.status_code == 200, res.text
        assert res.json()["ok"] is True
        abs_path = resolve_safe_path(emp["id"], path)
        assert abs_path.exists()
        assert abs_path.stat().st_size > 0


def test_sandbox_terminal_and_git(client, tmp_path, monkeypatch):
    from app.config import get_settings

    monkeypatch.setattr(get_settings(), "data_dir", tmp_path)
    emp = _employee_with_perms(client, {"code.execute": True, "git": True, "files.write": True})
    workspace_root(emp["id"])

    # Freigabe für terminal
    term = client.post(
        "/api/tools/invoke",
        json={
            "employee_id": emp["id"],
            "tool_name": "terminal.run",
            "arguments": {"command": "echo sandbox-ok"},
            "auto_approve": True,
        },
    ).json()
    assert term["ok"] is True
    assert "sandbox-ok" in term["data"]["stdout"]

    init = client.post(
        "/api/tools/invoke",
        json={"employee_id": emp["id"], "tool_name": "git.init", "arguments": {}},
    ).json()
    assert init["ok"] is True


def test_collaboration_handoff_and_loop_guard(client):
    a = client.post("/api/employees", json={"first_name": "A", "last_name": "One"}).json()
    b = client.post("/api/employees", json={"first_name": "B", "last_name": "Two"}).json()
    task = client.post(
        "/api/tasks",
        json={"title": "Kollab", "assignee_id": a["id"]},
    ).json()

    handoff = client.post(
        "/api/tools/invoke",
        json={
            "employee_id": a["id"],
            "task_id": task["id"],
            "tool_name": "task.handoff",
            "arguments": {"to_employee_id": b["id"], "note": "Bitte übernehmen"},
        },
    ).json()
    assert handoff["ok"] is True

    # Duplikat
    dup = client.post(
        "/api/tools/invoke",
        json={
            "employee_id": a["id"],
            "task_id": task["id"],
            "tool_name": "task.handoff",
            "arguments": {"to_employee_id": b["id"], "note": "Bitte übernehmen"},
        },
    ).json()
    assert dup["ok"] is False
    assert "duplicate_collaboration" in (dup["error"] or "")

    # Ping-Pong blockiert
    back = client.post(
        "/api/tools/invoke",
        json={
            "employee_id": b["id"],
            "task_id": task["id"],
            "tool_name": "task.handoff",
            "arguments": {"to_employee_id": a["id"], "note": "zurück"},
        },
    ).json()
    assert back["ok"] is False
    assert "loop_guard" in (back["error"] or "")


def test_qm_return(client):
    qm = client.post("/api/employees", json={"first_name": "Q", "last_name": "M"}).json()
    dev = client.post("/api/employees", json={"first_name": "D", "last_name": "Ev"}).json()
    task = client.post(
        "/api/tasks",
        json={"title": "Feature", "assignee_id": dev["id"], "status": "qualitaetskontrolle"},
    ).json()
    # force status via patch if needed
    client.patch(f"/api/tasks/{task['id']}", json={"status": "in_bearbeitung"})
    client.patch(f"/api/tasks/{task['id']}", json={"status": "qualitaetskontrolle"})

    result = client.post(
        "/api/tools/invoke",
        json={
            "employee_id": qm["id"],
            "task_id": task["id"],
            "tool_name": "task.qm_return",
            "arguments": {"feedback": "Bitte Tests ergänzen", "to_employee_id": dev["id"]},
        },
    ).json()
    assert result["ok"] is True
    updated = client.get(f"/api/tasks/{task['id']}").json()
    assert updated["status"] == "ueberarbeitung"


def test_messenger_dm_channel_search_attachment(client, tmp_path):
    emp = client.post("/api/employees", json={"first_name": "Chat", "last_name": "Bot"}).json()
    dm = client.post("/api/messenger/dm", json={"other_key": f"employee:{emp['id']}"}).json()
    assert dm["channel_type"] == "dm"

    msg = client.post(
        f"/api/messenger/channels/{dm['id']}/messages",
        json={"body": "Hallo Team, bitte Tagesbericht prüfen"},
    ).json()
    assert msg["id"]

    found = client.get("/api/messenger/search", params={"q": "Tagesbericht"}).json()
    assert any("Tagesbericht" in m["body"] for m in found)

    # Anhang
    files = {"file": ("notiz.txt", b"anhang-inhalt", "text/plain")}
    upload = client.post(
        f"/api/messenger/channels/{dm['id']}/messages/upload",
        data={"body": "mit Anhang"},
        files=files,
    )
    assert upload.status_code == 201
    history = client.get(f"/api/messenger/channels/{dm['id']}/messages").json()
    assert any(h["attachments"] for h in history)


def test_mcp_server_crud(client):
    created = client.post(
        "/api/mcp",
        json={"name": "demo-mcp", "transport": "http", "endpoint": "http://127.0.0.1:9/mcp"},
    )
    assert created.status_code == 201
    listed = client.get("/api/mcp").json()
    assert any(s["name"] == "demo-mcp" for s in listed)


def test_agent_tool_loop_with_mock(client, mock_openai_server, tmp_path, monkeypatch):
    from app.config import get_settings

    monkeypatch.setattr(get_settings(), "data_dir", tmp_path)
    provider = client.post(
        "/api/providers",
        json={
            "name": "Mock Tools",
            "provider_type": "openai_compatible",
            "base_url": mock_openai_server.base_url,
            "api_key": "test",
            "is_enabled": True,
        },
    ).json()
    emp = client.post(
        "/api/employees",
        json={
            "first_name": "Loop",
            "last_name": "Agent",
            "provider_id": provider["id"],
            "model_name": "mock-model",
            "permissions": {"files.read": True, "files.write": True, "messenger": True},
        },
    ).json()
    task = client.post(
        "/api/tasks",
        json={
            "title": "Schreibe Datei",
            "description": "TOOL_WRITE bitte Datei anlegen",
            "assignee_id": emp["id"],
            "start_work": True,
        },
    )
    assert task.status_code == 201

    deadline = time.time() + 10
    final = None
    while time.time() < deadline:
        final = client.get(f"/api/tasks/{task.json()['id']}").json()
        if final["status"] in {"wartet_auf_freigabe", "fehlgeschlagen", "wartet_auf_rueckmeldung"}:
            break
        time.sleep(0.2)
    assert final is not None
    assert final["status"] == "wartet_auf_freigabe"
    assert "Tools" in (final["result_summary"] or "") or "Datei" in (final["result_summary"] or "")
    path = resolve_safe_path(emp["id"], "ergebnis.txt")
    assert path.exists()
    assert "Echtes Testergebnis" in path.read_text(encoding="utf-8")