from __future__ import annotations

from app.security.crypto import decrypt_secret, encrypt_secret


def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_departments_seeded_and_crud(client):
    listed = client.get("/api/departments")
    assert listed.status_code == 200
    assert len(listed.json()) >= 7

    created = client.post(
        "/api/departments",
        json={"name": "Testlabor", "description": "Nur für Tests"},
    )
    assert created.status_code == 201
    dept_id = created.json()["id"]

    updated = client.patch(f"/api/departments/{dept_id}", json={"description": "Aktualisiert"})
    assert updated.status_code == 200
    assert updated.json()["description"] == "Aktualisiert"

    deleted = client.delete(f"/api/departments/{dept_id}")
    assert deleted.status_code == 204


def test_employee_permissions_and_profile(client):
    departments = client.get("/api/departments").json()
    dept_id = departments[0]["id"]
    created = client.post(
        "/api/employees",
        json={
            "first_name": "Anna",
            "last_name": "Schmidt",
            "personality": "präzise und ruhig",
            "position": "Entwicklerin",
            "department_id": dept_id,
            "skills": ["Python", "Tests"],
            "permissions": {"files.write": True, "code.execute": False},
            "system_prompt": "Du bist Anna, Senior-Entwicklerin.",
        },
    )
    assert created.status_code == 201
    body = created.json()
    assert body["permissions"]["files.write"] is True
    assert body["permissions"]["files.read"] is True
    assert body["work_status"] == "idle"


def test_task_statuses_and_kanban_fields(client):
    statuses = client.get("/api/tasks/statuses")
    assert statuses.status_code == 200
    values = [item["value"] for item in statuses.json()]
    assert len(values) == 10
    assert "in_bearbeitung" in values
    assert "wartet_auf_freigabe" in values

    task = client.post(
        "/api/tasks",
        json={"title": "API dokumentieren", "description": "OpenAPI prüfen", "priority": "hoch"},
    )
    assert task.status_code == 201
    assert task.json()["status"] == "offen"


def test_invalid_status_transition(client):
    task = client.post("/api/tasks", json={"title": "Status-Test"}).json()
    response = client.patch(
        f"/api/tasks/{task['id']}",
        json={"status": "abgeschlossen"},
    )
    assert response.status_code == 400


def test_api_key_encryption_roundtrip():
    token = encrypt_secret("sk-test-secret")
    assert token != "sk-test-secret"
    assert decrypt_secret(token) == "sk-test-secret"


def test_provider_without_key_is_reported(client):
    created = client.post(
        "/api/providers",
        json={
            "name": "Cloud Demo",
            "provider_type": "openai",
            "is_enabled": True,
        },
    )
    assert created.status_code == 201
    assert created.json()["has_api_key"] is False

    listed = client.get("/api/providers").json()
    assert any(not p["has_api_key"] for p in listed)


def test_emergency_stop(client):
    off = client.get("/api/system/emergency-stop")
    assert off.status_code == 200
    assert off.json()["active"] is False

    on = client.post("/api/system/emergency-stop", json={"active": True})
    assert on.status_code == 200
    assert on.json()["active"] is True

    dash = client.get("/api/dashboard")
    assert dash.status_code == 200
    assert dash.json()["emergency_stop"] is True

    client.post("/api/system/emergency-stop", json={"active": False})


def test_dashboard_and_action_logs(client):
    dash = client.get("/api/dashboard")
    assert dash.status_code == 200
    body = dash.json()
    assert "real_cost_usd_today" in body
    assert "virtual_cost_today" in body
    assert "system_resources" in body

    logs = client.get("/api/system/action-logs")
    assert logs.status_code == 200
    assert isinstance(logs.json(), list)


def test_start_task_without_provider_fails_clearly(client):
    employee = client.post(
        "/api/employees",
        json={"first_name": "Max", "last_name": "OhneKI", "position": "Tester"},
    ).json()
    task = client.post(
        "/api/tasks",
        json={
            "title": "Ohne Provider",
            "assignee_id": employee["id"],
            "start_work": True,
        },
    )
    assert task.status_code == 400
    detail = task.json()["detail"]
    assert detail["code"] == "provider_not_configured"