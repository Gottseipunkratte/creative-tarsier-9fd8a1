# Installationshilfe Windows 10/11 – auf dem Zielrechner ausführen
Write-Host "Virtuelle KI-Firma – Windows-Installation"
Write-Host "1) Python 3.12+, Node.js LTS, optional Ollama/LM Studio"
Write-Host "2) Backend: cd backend; pip install -r requirements.txt"
Write-Host "3) Frontend: cd frontend; npm install; npm run build"
Write-Host "4) Start Server: python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 (PYTHONPATH=backend)"
Write-Host "5) Tauri-Installer: cd desktop; npm install; npm run build:windows"
Write-Host "NSIS/MSI entstehen nur unter Windows (nicht in der Linux-Cloud-VM)."
