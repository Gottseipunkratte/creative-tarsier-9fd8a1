# Projektstatus – Virtuelle KI-Firma

**Aktuelle Phase:** 2 – Produktive Mitarbeiter (umgesetzt)  
**Branch:** `cursor/phase2-produktive-mitarbeiter-cdcc` (basiert auf Phase 1)  
**Phase-1-PR:** https://github.com/Gottseipunkratte/creative-tarsier-9fd8a1/pull/1 (unverändert; kein CI-Workflow im Repo)

## Fortschritt

| Bereich | Status |
|---------|--------|
| Phase 1 Grundsystem | erledigt (PR #1) |
| Tool-Registry + Rechte + Arbeitsbereiche | erledigt |
| Sandbox (Terminal/Code) | erledigt |
| Freigaben für gefährliche Aktionen | erledigt |
| Dateien/Git/Docs/Web/MCP | erledigt |
| Agenten-Schleife mit Tools | erledigt |
| Handoff / Rückfragen / QM + Loop-Schutz | erledigt |
| Messenger-Grundgerüst | erledigt |
| Tests | erledigt |
| Phase-2-PR (gestapelt auf PR 1) | eröffnet (#2) |

## Testergebnisse

- Backend: **21 passed** (pytest), inkl. Tool-Loop gegen lokalen OpenAI-kompatiblen Mock (`backend/tests/fixtures/`)
- Frontend: Vitest, Typecheck, Production-Build

## Changelog

### 2026-03-07 (Europe/Berlin)
- Phase 2: Tools, Sandbox, Freigaben, Dokumente, Git, Web/MCP, Agent-Tool-Loop, Kollaboration, Messenger
- Frontend: Werkzeuge, Messenger, MCP
- Migration `002_phase2`

### Früher
- Phase 1 Monorepo, Provider, Queue, Dashboard, WebSockets

## Nächste Phase (3)
Phaser-3-Büro mit Statusanimationen und Wegfindung.

## Hinweise
- Keine echten Provider-Keys in dieser Umgebung; Tests nutzen nur den Test-Mock.
- Phase-1-PR bleibt unangetastet (kein konfiguriertes GitHub Actions CI).
