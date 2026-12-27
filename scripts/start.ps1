$ErrorActionPreference = "Stop"

$ProjectRoot = Split-Path -Parent $PSScriptRoot
$BackendPython = Join-Path $ProjectRoot "backend\.venv\Scripts\python.exe"
$FrontendDirectory = Join-Path $ProjectRoot "frontend"

if (-not (Test-Path $BackendPython)) {
    throw "Backend environment not found. Run scripts\setup.ps1 first."
}

foreach ($port in 8000, 5173) {
    $listener = Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction SilentlyContinue
    if ($listener) {
        throw "Port $port is already in use. Stop the existing process or change the port."
    }
}

$backendJob = Start-Job -ScriptBlock {
    param($root, $python)
    Set-Location $root
    & $python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
} -ArgumentList $ProjectRoot, $BackendPython

$frontendJob = Start-Job -ScriptBlock {
    param($directory)
    Set-Location $directory
    & npm.cmd run dev
} -ArgumentList $FrontendDirectory

Write-Host "Campus AI is starting..."
Write-Host "Frontend: http://127.0.0.1:5173"
Write-Host "API:      http://127.0.0.1:8000"
Write-Host "API docs: http://127.0.0.1:8000/docs"
Write-Host "Press Ctrl+C to stop both local servers."

try {
    while ($true) {
        Receive-Job -Job $backendJob -ErrorAction SilentlyContinue
        Receive-Job -Job $frontendJob -ErrorAction SilentlyContinue
        Start-Sleep -Seconds 1
    }
}
finally {
    Stop-Job -Job $backendJob, $frontendJob -ErrorAction SilentlyContinue
    Remove-Job -Job $backendJob, $frontendJob -Force -ErrorAction SilentlyContinue
}
