$ErrorActionPreference = "Stop"

$projectRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$backendPath = Join-Path $projectRoot "backend"
$frontendPath = Join-Path $projectRoot "frontend"
$backendPython = Join-Path $backendPath ".venv\Scripts\python.exe"
$backendUrl = "http://127.0.0.1:8000"
$frontendUrl = "http://127.0.0.1:5173"

if (-not (Test-Path $backendPython)) {
    throw "Backend environment is missing. Run '$PSScriptRoot\setup.ps1' once, then start CartIQ again."
}
if (-not (Test-Path (Join-Path $frontendPath "node_modules"))) {
    throw "Frontend dependencies are missing. Run '$PSScriptRoot\setup.ps1' once, then start CartIQ again."
}
if (-not (Get-Command npm -ErrorAction SilentlyContinue)) {
    throw "npm was not found. Install Node.js, reopen VS Code, and run this command again."
}

function Test-PortInUse([int]$Port) {
    return @(
        Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue
    ).Count -gt 0
}

function Test-CartIQBackend {
    try {
        $response = Invoke-RestMethod -Uri "$backendUrl/api/health" -TimeoutSec 3
        return $response.status -eq "ok" -and $response.app -eq "CartIQ"
    }
    catch {
        return $false
    }
}

function Test-CartIQFrontend {
    try {
        $response = Invoke-WebRequest -Uri $frontendUrl -TimeoutSec 3 -UseBasicParsing
        return $response.StatusCode -eq 200 -and $response.Content.Contains("<title>CartIQ")
    }
    catch {
        return $false
    }
}

function Wait-ForCartIQBackend {
    param([int]$TimeoutSeconds = 120)

    $deadline = (Get-Date).AddSeconds($TimeoutSeconds)
    while ((Get-Date) -lt $deadline) {
        if (Test-CartIQBackend) {
            return
        }
        Start-Sleep -Seconds 1
    }
    throw "CartIQ's backend did not become ready within $TimeoutSeconds seconds. Read the backend PowerShell window for the startup error; the browser was not opened."
}

function Wait-ForCartIQFrontend {
    param([int]$TimeoutSeconds = 45)

    $deadline = (Get-Date).AddSeconds($TimeoutSeconds)
    while ((Get-Date) -lt $deadline) {
        if (Test-CartIQFrontend) {
            return
        }
        Start-Sleep -Seconds 1
    }
    throw "CartIQ's frontend did not become ready within $TimeoutSeconds seconds. Read the frontend PowerShell window for the startup error."
}

Write-Host "=== Starting CartIQ ===" -ForegroundColor Cyan

if (Test-PortInUse 8000) {
    if (-not (Test-CartIQBackend)) {
        throw "Port 8000 is already in use by another or unhealthy service. Stop that service and run this command again."
    }
    Write-Host "Reusing the CartIQ backend already running on port 8000." -ForegroundColor Yellow
}
else {
    Write-Host "Starting backend..." -ForegroundColor Gray
    Start-Process -FilePath "powershell.exe" `
        -WorkingDirectory $backendPath `
        -ArgumentList "-NoExit -ExecutionPolicy Bypass -Command `"& .\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000`""
}

Write-Host "Waiting for backend health check..." -ForegroundColor Gray
Wait-ForCartIQBackend
Write-Host "Backend ready: $backendUrl" -ForegroundColor Green

if (Test-PortInUse 5173) {
    if (-not (Test-CartIQFrontend)) {
        throw "Port 5173 is already in use by another or unhealthy service. Stop that service and run this command again."
    }
    Write-Host "Reusing the CartIQ frontend already running on port 5173." -ForegroundColor Yellow
}
else {
    Write-Host "Starting frontend..." -ForegroundColor Gray
    Start-Process -FilePath "powershell.exe" `
        -WorkingDirectory $frontendPath `
        -ArgumentList "-NoExit -ExecutionPolicy Bypass -Command `"npm run dev -- --host 127.0.0.1 --strictPort`""
}

Write-Host "Waiting for frontend and API proxy..." -ForegroundColor Gray
Wait-ForCartIQFrontend
try {
    $apiHealth = Invoke-RestMethod -Uri "$frontendUrl/api/health" -TimeoutSec 5
}
catch {
    throw "The frontend is running, but its /api proxy cannot reach the backend. Check the backend PowerShell window. Details: $($_.Exception.Message)"
}
if ($apiHealth.status -ne "ok" -or $apiHealth.app -ne "CartIQ") {
    throw "The frontend /api proxy returned an unexpected health response. Check that the CartIQ backend is running on port 8000."
}

Write-Host "CartIQ is ready: $frontendUrl" -ForegroundColor Green
Write-Host "API documentation: $backendUrl/docs" -ForegroundColor Gray
Start-Process $frontendUrl
