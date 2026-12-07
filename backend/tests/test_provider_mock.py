"""Tests gegen den lokalen OpenAI-kompatiblen Mock-Server (nur Test-Fixture)."""

from __future__ import annotations

import asyncio
import time

from app.providers.factory import build_provider
from app.providers.base import ChatMessage


def test_mock_openai_chat_and_models(mock_openai_server):
    provider = build_provider(
        "openai_compatible",
        api_key="test-key",
        base_url=mock_openai_server.base_url,
        settings={"pricing": {"default": {"input_per_1m": 1.0, "output_per_1m": 2.0}}},
    )

    async def _run():
        models = await provider.list_models()
        assert "mock-model" in models
        result = await provider.chat(
            [ChatMessage(role="user", content="Schreibe eine kurze Zusammenfassung.")],
            model="mock-model",
        )
        assert "[TEST-MOCK]" in result.content
        assert result.prompt_tokens == 12
        assert result.completion_tokens == 24
        assert result.real_cost_usd > 0

    asyncio.run(_run())
    assert mock_openai_server.request_count >= 1


def test_full_job_flow_with_mock_provider(client, mock_openai_server):
    provider = client.post(
        "/api/providers",
        json={
            "name": "Mock OpenAI",
            "provider_type": "openai_compatible",
            "base_url": mock_openai_server.base_url,
            "api_key": "test-key",
            "is_enabled": True,
            "settings": {"pricing": {"default": {"input_per_1m": 1.0, "output_per_1m": 2.0}}},
        },
    ).json()

    employee = client.post(
        "/api/employees",
        json={
            "first_name": "Clara",
            "last_name": "Mock",
            "position": "Assistentin",
            "provider_id": provider["id"],
            "model_name": "mock-model",
            "system_prompt": "Du bist Clara.",
            "virtual_salary": 3200,
        },
    ).json()

    task = client.post(
        "/api/tasks",
        json={
            "title": "Tagesbericht erstellen",
            "description": "Fasse offene Punkte zusammen.",
            "assignee_id": employee["id"],
            "start_work": True,
        },
    )
    assert task.status_code == 201

    # Runtime verarbeitet asynchron
    deadline = time.time() + 8
    final = None
    while time.time() < deadline:
        final = client.get(f"/api/tasks/{task.json()['id']}").json()
        if final["status"] in {"wartet_auf_freigabe", "fehlgeschlagen", "abgeschlossen"}:
            break
        time.sleep(0.2)

    assert final is not None
    assert final["status"] == "wartet_auf_freigabe"
    assert final["result_summary"]
    assert "[TEST-MOCK]" in final["result_summary"]

    costs = client.get("/api/system/costs").json()
    assert len(costs) >= 1
    assert costs[0]["real_cost_usd"] >= 0
    assert "virtual_cost" in costs[0]

    jobs = client.get("/api/jobs").json()
    assert any(job["status"] == "completed" for job in jobs)