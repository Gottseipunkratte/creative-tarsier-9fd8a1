#!/usr/bin/env bash
# Baut ein Backend-Sidecar mit PyInstaller (Linux x86_64).
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT/backend"
python3 -m pip install --quiet pyinstaller
ENTRY="$(mktemp /tmp/firma_backend_entry.XXXX.py)"
cat > "$ENTRY" <<'PY'
import uvicorn
from app.main import app

if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8000)
PY
PYTHONPATH=. python3 -m PyInstaller --noconfirm --onefile --name firma-backend "$ENTRY"
mkdir -p "$ROOT/desktop/src-tauri/binaries"
cp dist/firma-backend "$ROOT/desktop/src-tauri/binaries/firma-backend-x86_64-unknown-linux-gnu"
echo "Sidecar bereit: desktop/src-tauri/binaries/firma-backend-x86_64-unknown-linux-gnu"
echo "Hinweis: Windows-Sidecar muss auf Windows gebaut werden."
