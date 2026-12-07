# Admin- & Serverhandbuch

## Serverversion

- Docker: `docker compose up --build`
- Skript: `./scripts/start-server.sh` (baut Frontend und dient SPA)
- Health: `GET /health`
- Version: `GET /api/system/version`

## Authentifizierung

Standard lokal: Auth aus.  
Aktivieren: `POST /api/system/auth/enable` oder Umgebungsvariable `FIRMA_AUTH_TOKEN`.  
Header: `Authorization: Bearer <token>` oder `X-Firma-Token`.

## Backup / Restore

- UI: Seite **Backup**
- CLI: `PYTHONPATH=backend python scripts/backup_cli.py create|list|restore <datei>`
- Automatisch: ein Auto-Backup pro Tag (Setting `auto_backup_enabled`)
- Nach Restore Backend neu starten

## Limits & Not-Aus

- `max_parallel_requests`, `daily_token_limit`, `daily_cost_limit_usd`
- Not-Aus über UI oder `/api/system/emergency-stop`
- Automatisierung hat zusätzlichen Kosten-/Loop-Schutz

## Datenverzeichnisse

Unter `backend/data/`: `firma.db`, `workspaces/`, `projects/`, `voice/`, `avatars/`, `backups/`.

## PostgreSQL (optional)

```bash
export DATABASE_URL=postgresql+psycopg://user:pass@localhost:5432/firma
# pip install 'psycopg[binary]'  (bereits in requirements.txt)
```

SQLite bleibt Standard. Datei-Backup (`scripts/backup_cli.py`) gilt für SQLite; bei PostgreSQL `pg_dump` verwenden.

## Backup-Retention / Zielverzeichnis

Settings: `backup_retention_count` (Standard 14), `backup_target_dir` (leer = `data/backups`).

## Outbound nach Freigabe

- `outbound_webhook_url` / `outbound_webhook_mode` für `web.publish`
- `outbound_smtp_*` oder `outbound_message_webhook_url` für `messenger.external`
- `billing.spend` schreibt ins lokale Kosten-Ledger (kein Payment-Provider)

Mehrbenutzer: siehe `docs/MEHRBENUTZER.md` (entfällt).
