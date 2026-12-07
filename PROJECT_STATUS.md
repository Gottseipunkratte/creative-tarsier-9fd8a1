# Projektstatus – Virtuelle KI-Firma

**Aktuelle Phase:** 5 – Fertigstellung (umgesetzt, mit ehrlicher Lückenliste)  
**Branch:** `cursor/phase5-fertigstellung-cdcc` (basiert auf Phase 4)  
**PRs:** #1 · #2 · #4 · #5 · #6 Phase 5 (gestapelt auf #5)

## Fortschritt

| Bereich | Status |
|--------|--------|
| Phasen 1–4 | erledigt |
| Sicherheitstests + Härtung | erledigt |
| Leistungstests (Smoke) | erledigt |
| Backup/Restore UI+CLI (echter Restore-Test) | erledigt |
| Tauri-Scaffold + Scripts + CI | erledigt (siehe Grenzen) |
| Deutsche Doku (User/Admin/Dev/RTX) | erledigt |
| Spec-Abgleich + Lückenliste | erledigt |

## Testergebnisse (Phase 5)

- Backend-Pytest inkl. Security/Backup/Perf (Ziel: gesamte Suite grün)
- Frontend: Typecheck, Vitest inkl. Pathfinding-Perf-Smoke, Build
- Backup-Restore: echter Roundtrip (DB + Workspace-Datei)

## Changelog

### 2026-12-07 (Europe/Berlin)
- Phase 5: Security/Perf-Tests, Prompt-Guard, gefährliche Tools, Backup, Tauri/CI/Doku
- Spec-Lückenliste unten

## Spec-Abgleich & ehrliche Lücken-/Platzhalter-Liste

Bewertung gegen `/docs/project-spec.md` (Abschnitte 1–20). **Behoben in Phase 5**, wo machbar.

### Erfüllt / weitgehend erfüllt
1–9, 11–16 (Kern), 17 (ohne fertige Store-Installer), 18–19, 20 (kein Fake-KI-Output im Produktivpfad)

### Verbleibende Lücken (ehrlich)

| Thema | Status | Hinweis |
|------|--------|---------|
| **PostgreSQL optional** | Lücke | Nur SQLite produktiv; kein PG-Adapter |
| **Projektverwaltung Vertiefung** | Teilweise | Tasks/Kanban ja; Meilensteine/Abhängigkeiten/Deadlines/Änderungsverlauf nur rudimentär/fehlend |
| **Grafiken/Marketing-Tools** | Teilweise | Docs-Formate ja; echte Design-Tool-Anbindung fehlt |
| **Discord-Bots / Spiele als Produktlinie** | Lücke | Als mögliche IT-Aufträge denkbar, keine dedizierten Module |
| **Mitarbeiter: Profilbild-Upload / individuelles Sprite-Aussehen** | Teilweise | Felder vorhanden; Upload/Custom-Sprites begrenzt |
| **Leistungsstatistik je Mitarbeiter** | Teilweise | Kosten/Jobs/Tasks vorhanden; eigene Statistik-UI dünn |
| **Messenger: echte Push-Benachrichtigungen / Rich-Presence** | Teilweise | In-App + WS; keine OS-Push |
| **Sprachnachrichten-Transkription** | Optional deaktiviert | Nur wenn lokales Whisper vorhanden – sonst klar aus |
| **web.publish / messenger.external Versand** | Platzhalter nach Freigabe | Freigabepflicht echt; tatsächlicher Versandkanal nicht verdrahtet (bewusst, kein stiller Netz-Missbrauch) |
| **billing.spend Abbuchung** | Freigabe echt, Charge nein | Autorisierungspfad; keine Payment-Provider-Anbindung |
| **Sandbox-Isolation** | Gehärtet, nicht Container | Prozess+Pfad-Guards; kein gVisor/Firejail/seccomp-Profil |
| **Tauri Windows NSIS/MSI** | Nicht in Cloud-VM gebaut | Scaffold+Script+CI-Job-Vorlage; Build auf Windows 10/11 |
| **Tauri Linux Deb/AppImage** | Scaffold; Full-Bundle braucht Sidecar+WebKit-Deps | In CI nur Version-Check/`continue-on-error` |
| **Backend-Sidecar PyInstaller** | Script vorhanden | Nicht als fertiges Binary committen; lokal/CI bauen |
| **End-to-End Lasttest Phaser 60 fps** | Smoke only | Kein automatisierter GPU-Framebench |
| **Automatische Backups Rotation/Retention** | Teilweise | Tägliches Auto-Backup; keine Löschpolitik/Remote-Ziel |
| **Server Auth fein granular (RBAC UI)** | Teilweise | Token-Gate; kein Mehrbenutzer-RBAC |
| **Referenz-UI 1:1 Pixel-Parität** | Stil ok | Prozedurale Pixel-Assets, nicht die Original-Screenshots pixelgleich |

### Bewusst nicht gefälscht
- Keine erfundenen KI-Arbeitsergebnisse
- Keine vorgetäuschte Transkription ohne Engine
- Keine stillen externen Posts ohne konfigurierten Kanal
