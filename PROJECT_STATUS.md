# Projektstatus – Virtuelle KI-Firma

**Aktuelle Phase:** 1 – Grundsystem (umgesetzt)  
**Branch:** `cursor/phase1-grundsystem-cdcc`  
**Stand:** Phase 1 implementiert, getestet, PR vorbereitet.

## Fortschritt Phase 1

| Bereich | Status |
|---------|--------|
| Architekturplan | erledigt |
| Aufgabenliste | erledigt |
| Backend-Grundgerüst | erledigt |
| Frontend (DE, Hell/Dunkel) | erledigt |
| Provider + Queue + Limits | erledigt |
| Tests (pytest / vitest / typecheck / build) | erledigt |
| PR | in Arbeit |

## Testergebnisse

- Backend: `12 passed` (pytest), inkl. Job-Flow gegen lokalen OpenAI-kompatiblen Mock unter `backend/tests/fixtures/`
- Frontend: `2 passed` (vitest), `tsc` ok, Production-Build ok

## Changelog

### 2026-03-07 (Europe/Berlin)
- Monorepo auf FastAPI + React/Vite umgestellt
- `ARCHITECTURE.md`, `docs/TASKS.md`, `PROJECT_STATUS.md`
- Phase-1-Backend: Abteilungen, Mitarbeiter, Aufgaben (10 Status), Provider, Queue, Kosten, Logs, Not-Aus, Dashboard, WebSockets
- Phase-1-Frontend: deutschsprachiges Management-UI mit Hell-/Dunkelmodus
- Automatisierte Tests grün

## Nächste Phase (2)
Werkzeuge, Sandbox, Dateiarbeit, Zusammenarbeit/QM, Messenger-Grundgerüst – weiterhin ohne simulierte Ergebnisse.

## Bekannte Einschränkungen
- Keine echten Provider-API-Schlüssel in dieser Umgebung; Tests nutzen lokalen Mock.
- Phaser-Büro, produktive Tools/Sandbox, Second Brain, Tauri: spätere Phasen.
