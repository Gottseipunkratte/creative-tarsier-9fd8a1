# Aufgabenliste – Virtuelle KI-Firma

## Phase 1 – Grundsystem

### Dokumentation
- [x] ARCHITECTURE.md
- [x] docs/TASKS.md
- [x] PROJECT_STATUS.md anlegen und pflegen

### Backend
- [x] FastAPI-App, Config, SQLite + SQLAlchemy + Alembic
- [x] Modelle: Abteilungen, Mitarbeiter, Aufgaben, Provider, Kosten, Logs, Settings, Jobs
- [x] CRUD Abteilungen / Mitarbeiter / Aufgaben (10 Status)
- [x] Provider-Interface + Adapter
- [x] Verschlüsselte API-Schlüssel, Queue, Limits, Retries, Kosten, Not-Aus, Dashboard, WebSockets
- [x] pytest + Mock-OpenAI-Server (nur Tests)

### Frontend
- [x] Vite + React + TypeScript, UI Deutsch, Hell/Dunkel, Dashboard, Verwaltung, Kanban, Provider, Logs

---

## Phase 2 – Produktive Mitarbeiter (aktuell)

- [x] Tool-Registry + Berechtigungsprüfung
- [x] Dateiverwaltung (Arbeitsbereiche, Projektordner)
- [x] Code/Terminal in Sandbox
- [x] Dokumente (PDF, DOCX, XLSX, PPTX)
- [x] Git-Operationen (Push mit Freigabe)
- [x] Internetrecherche / HTTP + MCP-Anbindung
- [x] Agenten-Schleife mit Tool-Aufrufen
- [x] Zusammenarbeit: Weitergabe, Rückfragen, Loop-/Duplikatschutz
- [x] Qualitätsmanagement-Rückgabe zur Überarbeitung
- [x] Freigabepflicht für gefährliche Aktionen
- [x] Messenger (DM, Kanäle, Verlauf, Suche, Anhänge)
- [x] Tests für Tools/Sandbox/Messenger/Kollaboration

---

## Phase 3 – Virtuelles Büro (aktuell)

- [x] Phaser-3-Szene, Pixel-Art-Büro (prozedurale Assets)
- [x] Räume laut Spezifikation + neue Räume hinzufügen
- [x] Mitarbeiter-Sprites, A*-Wegfindung
- [x] Animationen an echten `work_status`/Tool-Events (WebSocket)
- [x] Klick → Profil (Aufgaben, Fähigkeiten, Chat, Erinnerungen)
- [x] Kontextmenüs, Statussymbole, Fortschrittsbalken
- [x] Besprechungssystem inkl. sichtbarer Teilnehmer im Raum
- [x] Tests (Wegfindung, Status-Mapping, Meetings) + Preview-Screenshot

---

## Phase 4 – Erweiterungen

- [x] Second Brain (FTS, Kategorien, Verknüpfungen, persönliches Gedächtnis)
- [x] Automatisierung / Zeitplaner
- [x] Virtuelle Wirtschaft (abschaltbar)
- [x] Erweiterte Statistiken / Dashboard (CPU/RAM/GPU/VRAM)
- [x] Optionale Sprachnachrichten
- [x] Serverversion (Browserzugriff, Auth-Token, Docker)
- [x] RTX 2080 Ti Modell-Presets
- [x] Besprechungen (Diskussion, Protokolle, Abstimmungen) – Phase 3
- [x] Messenger-Erweiterungen – Phase 2/3 Basis

---

## Phase 5 – Fertigstellung

- [x] Sicherheitstests (Prompt Injection, Rechte, Sandbox, Freigaben, Not-Aus, Key-Verschlüsselung)
- [x] Leistungstests (Queue/SQLite/Pathfinding-Smoke)
- [x] Bugfixes / Härtung (Sandbox-Escape, externe Tools, Prompt-Guard)
- [x] Tauri-Projekt + Build-/Install-Skripte + CI (Windows-Installer nur auf Windows baubar)
- [x] Backup/Wiederherstellung (UI + CLI, Restore getestet)
- [x] Benutzer-/Admin-/Entwickler-/RTX-Dokumentation
- [x] Spec-Abgleich + Lückenliste in PROJECT_STATUS.md
- [x] Restlücken: Projekte vertieft, Avatare/Sprites, Design/Discord-Tools, PostgreSQL optional, Backup-Retention, Desktop-Notifications, Outbound nach Freigabe
