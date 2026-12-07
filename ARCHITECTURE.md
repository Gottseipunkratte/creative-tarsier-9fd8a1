# Architektur: Virtuelle KI-Firma (AI Company Manager)

Verbindliche Spezifikation: siehe Nutzerauftrag (docs/project-spec im Agent Store). UI komplett auf Deutsch.

## 1. Monorepo-Struktur

```
/
├── ARCHITECTURE.md
├── PROJECT_STATUS.md
├── README.md
├── docs/
│   └── TASKS.md
├── backend/                 # Python 3.12 + FastAPI
│   ├── app/
│   │   ├── main.py
│   │   ├── config.py
│   │   ├── db/              # Engine, Session, Base
│   │   ├── models/          # SQLAlchemy ORM
│   │   ├── schemas/         # Pydantic
│   │   ├── api/             # REST-Router
│   │   ├── providers/       # Einheitliches KI-Provider-Interface
│   │   ├── agents/          # Queue, Runtime, Limits, Loop-Schutz
│   │   ├── security/        # Verschlüsselung, Rechte, Not-Aus
│   │   ├── tools/           # Tool-Registry (Phase 2+)
│   │   ├── sandbox/         # Ausführungssandbox (Phase 2+)
│   │   └── websocket/       # Live-Events
│   ├── alembic/             # Migrationen
│   ├── tests/
│   └── requirements.txt
├── frontend/                # React + TypeScript + Vite
│   ├── src/
│   │   ├── api/
│   │   ├── components/
│   │   ├── pages/
│   │   ├── hooks/
│   │   ├── store/
│   │   ├── theme/
│   │   ├── office/          # Phaser 3 (Phase 3)
│   │   └── i18n/            # Deutsche UI-Texte
│   └── package.json
├── desktop/                 # Tauri-Verpackung (Phase 5)
└── server/                  # Optionale Serverversion (Phase 4/5)
```

Altes Firebase/Electron-Spiel-Scaffold wird durch dieses Monorepo ersetzt.

## 2. Backend-Module

| Modul | Verantwortung |
|-------|---------------|
| `api/` | REST: Abteilungen, Mitarbeiter, Aufgaben, Provider, Dashboard, Not-Aus, Aktionsprotokoll |
| `models/` | Persistenz (SQLite via SQLAlchemy) |
| `providers/` | Einheitliches Interface für OpenAI, Anthropic, Gemini, xAI, Ollama, LM Studio, OpenAI-kompatibel |
| `agents/` | Aufgabenwarteschlange, Parallelitätslimit, Retries, Token-/Kostenlimits, Loop-Schutz |
| `security/` | Fernet-Verschlüsselung für API-Schlüssel, Berechtigungschecks, globaler Not-Aus |
| `websocket/` | Live-Events an Frontend (Status, Kosten, Queue, Not-Aus) |
| `tools/` | Tool-Registry mit Rechteprüfung (Phase 2) |
| `sandbox/` | Isolierte Programmausführung (Phase 2) |

## 3. Datenmodell (Phase 1)

### departments
- id, name, description, created_at, updated_at

### employees
- id, first_name, last_name, gender, appearance, avatar_url
- personality, position, department_id (FK)
- skills (JSON), specializations (JSON), experience_years
- virtual_salary, work_hours (JSON)
- system_prompt, memory (JSON)
- provider_id (FK, nullable), model_name
- permissions (JSON), work_status, is_active
- created_at, updated_at

### tasks
- id, title, description, status (10 Werte), priority
- department_id, assignee_id, project_id (nullable Phase 1)
- parent_task_id, tags (JSON)
- created_at, updated_at, completed_at

**Status:** `offen`, `geplant`, `zugewiesen`, `in_bearbeitung`, `wartet_auf_rueckmeldung`, `qualitaetskontrolle`, `ueberarbeitung`, `wartet_auf_freigabe`, `abgeschlossen`, `fehlgeschlagen`

### ai_providers
- id, name, provider_type, base_url
- api_key_encrypted, is_enabled, settings (JSON)
- created_at, updated_at

### cost_records
- id, employee_id, task_id, provider_id
- model_name, prompt_tokens, completion_tokens
- real_cost_usd, virtual_cost, created_at
- Klar getrennt: echte API-Kosten vs. virtuelle Firmenkosten

### action_logs
- id, actor_type (`user`/`employee`/`system`), actor_id
- action, details (JSON), created_at

### system_settings
- key, value (JSON) — u. a. `emergency_stop`, `max_parallel_requests`, `daily_token_limit`, `daily_cost_limit_usd`

### agent_jobs (Queue)
- id, employee_id, task_id, status (`queued`/`running`/`completed`/`failed`/`cancelled`)
- attempts, max_attempts, last_error, result (JSON)
- created_at, started_at, finished_at

## 4. Provider-System

```
LLMProvider (ABC)
  ├── chat(messages, model, **kwargs) -> ChatResult
  ├── list_models() -> list[str]
  └── estimate_cost(usage) -> Decimal

ChatResult: content, prompt_tokens, completion_tokens, real_cost_usd, raw
```

Implementierungen:
- `OpenAIProvider`, `AnthropicProvider`, `GeminiProvider`, `XAIProvider`
- `OllamaProvider`, `LMStudioProvider`, `OpenAICompatibleProvider`

Ohne konfigurierten/aktivierten Provider: API liefert klare Fehler (`provider_not_configured`), Frontend zeigt Hinweis — **keine erfundenen Antworten**.

API-Schlüssel werden mit Fernet (Schlüssel aus `ENCRYPTION_KEY` / abgeleitet) verschlüsselt gespeichert; Klartext nie in Logs.

## 5. Agenten-Laufzeit (Queue / Limits / Loop-Schutz / Tools)

1. Aufgabe wird zugewiesen → Job in `agent_jobs` (Status `queued`).
2. Worker-Pool (asyncio) holt Jobs bis `max_parallel_requests`.
3. Vor Start: Not-Aus prüfen, Tages-Token-/Kostenlimit prüfen, Mitarbeiter aktiv + Provider gesetzt.
4. Ausführung: `run_agent_with_tools` – LLM mit Tool-Schema, bis zu 8 Iterationen Tool→Ergebnis→LLM.
5. Bei Fehler: Retry bis `max_attempts`; danach `fehlgeschlagen`.
6. Loop-Schutz: kein Doppel-Enqueue aktiver Jobs; Kollaboration mit Fingerprint-/Ping-Pong-/Kettenlimit-Schutz.
7. Kosten in `cost_records` buchen; Events via WebSocket.

## 6. Tool- und Berechtigungssystem (Phase 2)

- `app/tools/registry.py`: zentrale Registry mit Permission-Check.
- Tools u. a.: `files.*`, `docs.pdf|docx|xlsx|pptx`, `git.*`, `terminal.run`, `web.fetch|search`, `mcp.*`, `task.handoff|ask|qm_return`.
- Gefährliche Tools (`files.delete`, `terminal.run`, `git.push`, …) erzeugen `approval_requests` und laufen erst nach CEO-Freigabe.
- Arbeitsbereiche: `data/workspaces/{employee_id}/`, gemeinsame Projekte unter `data/projects/`.

## 7. Sandbox (Phase 2)

- `app/sandbox/executor.py`: Subprocess mit cwd im Workspace, Timeout, bereinigtem Env, Path-Traversal-Schutz.
- Netzwerk standardmäßig aus (`network=False`), für `git.push`/explizite Aufrufe optional an.

## 8. WebSocket-Events

Endpoint: `/ws`

Events (JSON):
- `task.updated`, `employee.status`, `job.queued|running|completed|failed`
- `cost.recorded`, `dashboard.updated`, `emergency_stop`, `action.logged`
- `provider.status` (verbunden / nicht konfiguriert)

## 9. Frontend-Struktur

- Layout: Sidebar + Header + Hauptbereich (angelehnt an UI-Referenzen, deutsch, hell/dunkel).
- Seiten Phase 1: Dashboard, Mitarbeiter, Abteilungen, Aufgaben (Kanban), Provider-Einstellungen, Aktionsprotokoll.
- Theme via CSS-Variablen; Umschalter Hell/Dunkel.
- WebSocket-Hook für Live-Updates.
- Phaser-Platzhalter-Route „Büro“ (Phase 3).

## 10. Phaser-Integration (Phase 3)

- Modul `frontend/src/office/` mit Phaser 3.
- Büro-Räume, Wegfindung, Animationen an `work_status` gekoppelt.
- Phase 1: nur Navigationspunkt und Hinweis.

## 11. Tauri-Verpackung (Phase 5)

- `desktop/` mit Tauri 2: Frontend-Build + eingebettetes/lokales Backend.
- Windows 10/11 und Linux Mint.

## 12. Serverversion (Phase 4/5)

- Backend als Dienst; Frontend per Browser.
- Optional PostgreSQL statt SQLite.
- Auth für Multi-User später; Phase 1 Single-User lokal.

## 13. Sicherheit (Phase 1 Kern)

- Verschlüsselte API-Schlüssel
- Aktionsprotokoll aller relevanten Mutationen
- Globaler Not-Aus (stoppt Queue und neue Jobs)
- Keine simulierten KI-Antworten

## 14. Tests

- Backend: pytest (API, Provider-Interface mit lokalem OpenAI-kompatiblem Mock-Server als Fixture, Queue, Limits, Not-Aus, Verschlüsselung).
- Frontend: Typecheck, Build, Vitest für Kernlogik.
- Mock-Server nur unter `backend/tests/fixtures/` — nie im Produktivcode.
