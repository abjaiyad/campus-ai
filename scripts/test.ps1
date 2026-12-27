$ErrorActionPreference = "Stop"

$ProjectRoot = Split-Path -Parent $PSScriptRoot
$LegacyPython = Join-Path $ProjectRoot ".venv\Scripts\python.exe"
if (-not (Test-Path $LegacyPython)) {
    $LegacyPython = Join-Path $ProjectRoot ".venv_py313\Scripts\python.exe"
}
$BackendPython = Join-Path $ProjectRoot "backend\.venv\Scripts\python.exe"

if (-not (Test-Path $LegacyPython)) {
    throw "Legacy Python environment not found. Run scripts\setup.ps1 or restore .venv."
}
if (-not (Test-Path $BackendPython)) {
    throw "Backend Python environment not found. Run scripts\setup.ps1."
}

Set-Location $ProjectRoot
& $LegacyPython -m unittest discover -s tests -p "test_*.py" -v
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

& $BackendPython -m pytest backend\tests -q
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

Push-Location (Join-Path $ProjectRoot "frontend")
try {
    & npm.cmd test
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
    & npm.cmd run lint
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
    & npm.cmd run build
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
    & npm.cmd run e2e
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
}
finally {
    Pop-Location
}
