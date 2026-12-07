# Virtuelle KI-Firma (AI Company Manager)

Vollständige virtuelle Firma mit KI-Mitarbeitern: Verwaltung, echte Aufgabenbearbeitung über konfigurierbare LLM-Provider, Dashboard und WebSockets. UI komplett auf Deutsch.

## Struktur

- `backend/` – Python FastAPI + SQLite (SQLAlchemy, Alembic)
- `frontend/` – React + TypeScript (Vite)
- `ARCHITECTURE.md` – Architekturplan
- `docs/TASKS.md` – Phasen-Aufgabenliste
- `PROJECT_STATUS.md` – aktueller Fortschritt

## Schnellstart

### Backend

```bash
cd backend
pip install -r requirements.txt
PYTHONPATH=. python -m uvicorn app.main:app --reload --port 8000
```

### Frontend

```bash
cd frontend
npm install
npm run dev
```

Öffnen: http://127.0.0.1:5173

## Tests

```bash
# Backend
cd backend && PYTHONPATH=. python -m pytest -q

# Frontend
cd frontend && npm run typecheck && npm test && npm run build
```

Der OpenAI-kompatible Mock-Server liegt nur unter `backend/tests/fixtures/` und wird nicht im Produktivcode verwendet.

## Serverversion

```bash
# Docker
docker compose up --build

# oder Startskript (baut Frontend und dient SPA über FastAPI)
./scripts/start-server.sh
```

Optional Auth: `FIRMA_AUTH_TOKEN=...` oder `POST /api/system/auth/enable`.  
RTX-2080-Ti-Presets: `GET /api/presets/rtx-2080-ti` bzw. `docs/rtx-2080-ti-presets.md`.

## Dokumentation

- `docs/BENUTZERHANDBUCH.md`
- `docs/ADMIN-SERVER.md`
- `docs/ENTWICKLER.md`
- `docs/LOKALE-KI-RTX-2080-TI.md`
- Desktop/Tauri: `desktop/README.md` (Windows-Installer nur unter Windows baubar)

## Backup

```bash
PYTHONPATH=backend python3 scripts/backup_cli.py create --label manuell
PYTHONPATH=backend python3 scripts/backup_cli.py list
PYTHONPATH=backend python3 scripts/backup_cli.py restore backup_....zip
```

## Phase 1 Funktionen

- Mitarbeiter- und Abteilungsverwaltung
- Aufgaben mit 10 Status + Kanban
- KI-Provider (OpenAI, Anthropic, Gemini, xAI, Ollama, LM Studio, OpenAI-kompatibel)
- Verschlüsselte API-Schlüssel, Queue, Limits, Retries, Kosten (echt/virtuell)
- Aktionsprotokoll, Not-Aus, Dashboard, WebSockets
- Hell-/Dunkelmodus
