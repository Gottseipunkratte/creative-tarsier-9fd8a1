#!/usr/bin/env bash
# Installationshilfe für Linux Mint / Debian-ähnlich
set -euo pipefail
echo "Virtuelle KI-Firma – Linux-Installation"
echo "1) Dependencies: python3, nodejs, npm, optional ollama"
echo "2) Backend: cd backend && pip install -r requirements.txt"
echo "3) Frontend: cd frontend && npm install && npm run build"
echo "4) Start: ./scripts/start-server.sh"
echo "5) Desktop (optional): cd desktop && npm install && npm run build:linux"
echo "Hinweis: WebKitGTK-Dev-Pakete für Tauri-Builds nötig (libwebkit2gtk-4.1-dev)."
