# Aufgabenliste – Virtuelle KI-Firma

## Phase 1 – Grundsystem (aktuell)

### Dokumentation
- [x] ARCHITECTURE.md
- [x] docs/TASKS.md
- [x] PROJECT_STATUS.md anlegen und pflegen

### Backend
- [x] FastAPI-App, Config, SQLite + SQLAlchemy + Alembic
- [x] Modelle: Abteilungen, Mitarbeiter, Aufgaben, Provider, Kosten, Logs, Settings, Jobs
- [x] CRUD Abteilungen
- [x] CRUD Mitarbeiter (Profil, Persönlichkeit, Rechte, Modell)
- [x] Aufgabenverwaltung mit 10 Status + Statusübergängen
- [x] Provider-Interface + Adapter (OpenAI, Anthropic, Gemini, xAI, Ollama, LM Studio, OpenAI-kompatibel)
- [x] Verschlüsselte API-Schlüssel
- [x] Queue, Parallelitätslimit, Token-/Kostenlimits, Retries
- [x] Kostenerfassung (echt vs. virtuell)
- [x] Aktionsprotokoll
- [x] Not-Aus
- [x] Dashboard-API
- [x] WebSocket-Events
- [x] pytest + Mock-OpenAI-Server (nur Tests)

### Frontend
- [x] Vite + React + TypeScript, UI komplett Deutsch
- [x] Hell-/Dunkelmodus
- [x] Layout (Sidebar, Header)
- [x] Dashboard
- [x] Mitarbeiterverwaltung
- [x] Abteilungsverwaltung
- [x] Aufgaben-Kanban (10 Status)
- [x] Provider-Einstellungen (klarer Hinweis ohne Provider)
- [x] Aktionsprotokoll-Ansicht
- [x] Not-Aus-Steuerung
- [x] WebSocket-Anbindung
- [x] Typecheck + Build + Vitest

---

## Phase 2 – Produktive Mitarbeiter

- [ ] Tool-Registry + Berechtigungsprüfung
- [ ] Dateiverwaltung (Arbeitsbereiche, Projektordner)
- [ ] Code schreiben/ausführen in Sandbox
- [ ] Dokumente (PDF, DOCX, XLSX, PPTX)
- [ ] Git-Operationen (mit Freigabe)
- [ ] Internetrecherche / MCP-Anbindung
- [ ] Zusammenarbeit: Aufgaben weitergeben, Rückfragen
- [ ] Qualitätsmanagement-Workflow
- [ ] Loop-Schutz erweitert (Doppelarbeit, unkontrollierte Ketten)
- [ ] Messenger (DM, Gruppen, Kanäle) – Grundgerüst
- [ ] Tests für Tools/Sandbox

---

## Phase 3 – Virtuelles Büro

- [ ] Phaser-3-Szene, Pixel-Art-Büro
- [ ] Räume laut Spezifikation
- [ ] Mitarbeiter-Sprites, Wegfindung
- [ ] Animationen an echten `work_status` koppeln
- [ ] Klick → Profil/Chat/Aufgaben
- [ ] Besprechungsräume visuell
- [ ] Anpassbare Einrichtung (Grundlage)

---

## Phase 4 – Erweiterungen

- [ ] Second Brain (FTS, Kategorien, Verknüpfungen, persönliches Gedächtnis)
- [ ] Automatisierung / Zeitplaner
- [ ] Virtuelle Wirtschaft (abschaltbar)
- [ ] Erweiterte Statistiken
- [ ] Optionale Sprachnachrichten
- [ ] Serverversion (Browserzugriff)
- [ ] Besprechungen (Diskussion, Protokolle, Abstimmungen)
- [ ] Vollständiger Messenger

---

## Phase 5 – Fertigstellung

- [ ] Sicherheitstests (Prompt Injection, Rechte, Sandbox)
- [ ] Leistungstests
- [ ] Bugfixes
- [ ] Tauri-Desktop-Installer (Windows/Linux)
- [ ] Backup/Wiederherstellung
- [ ] Benutzerdokumentation
- [ ] Abschluss-QA
