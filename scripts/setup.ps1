$ErrorActionPreference = "Stop"
Write-Host "=== Setting up CartIQ ===" -ForegroundColor Cyan
Push-Location backend
if (-not (Test-Path .venv)) { python -m venv .venv }
& .\.venv\Scripts\python.exe -m pip install --upgrade pip
& .\.venv\Scripts\pip.exe install -r requirements.txt
& .\.venv\Scripts\python.exe -m ml.run_all
& .\.venv\Scripts\python.exe -m app.seed
Pop-Location
Push-Location frontend
npm install
Pop-Location
Write-Host "Setup complete! Run .\scripts\start.ps1 to launch." -ForegroundColor Green
