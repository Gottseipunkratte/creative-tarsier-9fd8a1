# Desktop (Tauri) – Virtuelle KI-Firma

Tauri-2-Hülle um das React-Frontend. Das FastAPI-Backend läuft als **Sidecar** (`firma-backend`).

## Was in dieser Cloud-VM gebaut werden kann

| Artefakt | Hier möglich? | Hinweis |
|----------|---------------|---------|
| Projekt-Scaffold, Scripts, CI-Workflow | ja | enthalten |
| Linux Deb/AppImage | nur mit WebKitGTK/Build-Deps | oft in CI/Linux-Mint-Host |
| Windows NSIS/MSI | **nein** in dieser Linux-VM | auf Windows 10/11 bauen |
| Backend-Sidecar (PyInstaller) | eingeschränkt | Script vorhanden |

## Lokal bauen

```bash
# 1) Frontend
cd frontend && npm install && npm run build

# 2) Backend-Sidecar (optional)
./scripts/build-sidecar.sh

# 3) Tauri
cd desktop && npm install
npm run build:linux    # auf Linux Mint / Ubuntu mit WebKit
npm run build:windows  # nur unter Windows
```

Install-Skripte: `scripts/install-linux.sh`, `scripts/install-windows.ps1`.
