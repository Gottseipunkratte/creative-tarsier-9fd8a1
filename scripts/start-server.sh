#!/usr/bin/env bash
# Serverversion starten (Backend + optional gebautes Frontend)
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

export PYTHONPATH="${ROOT}/backend${PYTHONPATH:+:$PYTHONPATH}"
export FIRMA_AUTH_TOKEN="${FIRMA_AUTH_TOKEN:-}"
mkdir -p "${ROOT}/backend/data/workspaces" "${ROOT}/backend/data/voice"

if [[ "${BUILD_FRONTEND:-1}" == "1" ]]; then
  if [[ -d "$ROOT/frontend" ]]; then
    (cd "$ROOT/frontend" && npm install && npm run build)
    mkdir -p "$ROOT/backend/app/static"
    rm -rf "$ROOT/backend/app/static/"*
    cp -R "$ROOT/frontend/dist/." "$ROOT/backend/app/static/"
  fi
fi

cd "$ROOT/backend"
exec python -m uvicorn app.main:app --host "${HOST:-0.0.0.0}" --port "${PORT:-8000}"
