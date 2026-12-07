# Projektstatus – Virtuelle KI-Firma

**Aktuelle Phase:** 5 + Restlücken-Abschluss  
**Branch:** `cursor/phase5-restluecken-cdcc` (basiert auf Phase 5)  
**PRs:** #1 · #2 · #4 · #5 · #6 · #7 Restlücken (gestapelt auf #6)

## Fortschritt

| Bereich | Status |
|--------|--------|
| Phasen 1–5 | erledigt |
| Projektverwaltung (Meilensteine, Deps/Blocker, Unteraufgaben, Deadlines, Verlauf, Issues, Dateien, Statusberichte + UI) | erledigt |
| Profilbild-Upload + Sprite-/Aussehen-Editor | erledigt |
| Design-Tool `image.generate` + Discord-Bot-Scaffold | erledigt |
| PostgreSQL optional (`DATABASE_URL`) | erledigt |
| Backup-Retention + Zielverzeichnis | erledigt |
| Desktop-Notifications (Web Notification API) | erledigt |
| Outbound nach Freigabe (Webhook/SMTP/Ledger) | erledigt |
| Mehrbenutzer | entfällt (dokumentiert) |

## Testergebnisse

- Backend: **55 passed**
- Frontend: Typecheck, Vitest, Build ok

## Changelog

### 2026-12-07 (Europe/Berlin)
- Restlücken: Projekte, Avatare/Sprites, Design/Discord-Tools, PG, Backup-Retention, Desktop-Notify, Outbound-Ausführung
- Migration `005_gaps`

## Noch offene Punkte (ehrlich)

| Thema | Status |
|------|--------|
| **Windows NSIS/MSI / voller Tauri-Bundle** | Nur auf Ziel-OS / mit Sidecar+WebKit |
| **Image-API ohne Konfiguration** | Schreibt Platzhalter + Meta – echte Bilder nur mit `image_api_url` |
| **SMTP/Webhook ohne Config** | Nach Freigabe ehrlich `not_configured` / kein stiller Versand |
| **billing.spend** | Lokales Ledger, kein Stripe/PayPal |
| **Sandbox** | Prozess/Pfad-Guards, kein Container |
| **Phaser nutzt Sprite-Farben** | Config gespeichert; Pixel-Sprite-Rendering noch generisch |
| **Backup bei PostgreSQL** | `pg_dump`, nicht ZIP-SQLite-Pfad |
| **60‑fps GPU-Bench / OS-Push nativ** | Browser-Notifications ja; kein separates Push-Backend |
| **Retention Remote-Ziel (S3)** | Nur lokales Zielverzeichnis |
