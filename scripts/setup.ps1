param([string]$PythonExecutable = "python")

$ErrorActionPreference = "Stop"

$ProjectRoot = Split-Path -Parent $PSScriptRoot
$BackendVenv = Join-Path $ProjectRoot "backend\.venv"
$LegacyVenv = Join-Path $ProjectRoot ".venv"

Write-Host "Campus AI V1.5 setup"
Write-Host "Project: $ProjectRoot"

if (-not (Get-Command $PythonExecutable -ErrorAction SilentlyContinue)) {
    throw "Python was not found on PATH. Install Python 3.13 or a supported Python version."
}
if (-not (Get-Command node -ErrorAction SilentlyContinue) -or
    -not (Get-Command npm.cmd -ErrorAction SilentlyContinue)) {
    throw "Install Node.js and npm (Node.js 24 recommended) and reopen PowerShell."
}

function Install-Environment($venv, $requirements) {
    if (-not (Test-Path (Join-Path $venv "Scripts\python.exe"))) {
        & $PythonExecutable -m venv $venv
        if ($LASTEXITCODE -ne 0) { throw "Virtual environment creation failed: $venv" }
    }
    $venvPython = Join-Path $venv "Scripts\python.exe"
    & $venvPython -m pip install -r $requirements
    if ($LASTEXITCODE -ne 0) { throw "Dependency installation failed: $requirements" }
}

Install-Environment $BackendVenv (Join-Path $ProjectRoot "backend\requirements.txt")
Install-Environment $LegacyVenv (Join-Path $ProjectRoot "requirements.txt")

Push-Location (Join-Path $ProjectRoot "frontend")
try {
    & npm.cmd ci
    if ($LASTEXITCODE -ne 0) { throw "npm ci failed." }
}
finally {
    Pop-Location
}
Write-Host "Setup complete. Run scripts\start.ps1. To run browser tests, first install Playwright Chromium and Firefox (see README)."
