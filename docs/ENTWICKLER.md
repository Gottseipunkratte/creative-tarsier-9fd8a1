# Entwicklerhandbuch / Erweiterung

## Stack

- Backend: FastAPI, SQLAlchemy, Alembic, SQLite, WebSockets
- Frontend: React + TypeScript + Vite, Phaser 3
- Desktop: Tauri 2 + Backend-Sidecar
- Tests: pytest, Vitest

## Neue Tools

1. Handler in `backend/app/tools/`
2. `ToolSpec` in `registry.py` registrieren
3. Bei Gefahr `dangerous=True` / Eintrag in `DANGEROUS_TOOLS`
4. Tests in `backend/tests/`

## Neue Abteilungen / Modelle

Seed in `seed.py`, Migration bei Schemaänderungen unter `alembic/versions/`.

## Provider

Einheitliche Schnittstelle in `backend/app/providers/`. Lokal: Ollama / LM Studio (OpenAI-kompatibel).

## Prompt-Injection

Externe Webinhalte werden über `security/prompt_guard.py` gekapselt, bevor sie in Tool-Ergebnisse fließen.

## CI

`.github/workflows/ci.yml` – Backend-Pytest, Frontend Typecheck/Test/Build, Desktop-Scaffold-Check.
