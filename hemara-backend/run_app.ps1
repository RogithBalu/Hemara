# Hemara Fullstack Startup Script for Windows
Write-Host "==============================================" -ForegroundColor Cyan
Write-Host "  Starting Hemara Fullstack Application" -ForegroundColor Cyan
Write-Host "==============================================" -ForegroundColor Cyan

$ROOT_DIR = Get-Location
$HEMARA_DIR = "$ROOT_DIR\Hemara"
$VENV_PYTHON = "$HEMARA_DIR\.venv\Scripts\python.exe"

if (Test-Path $VENV_PYTHON) {
    $PYTHON = $VENV_PYTHON
} else {
    $PYTHON = "python"
}

$env:PYTHONPATH = "$HEMARA_DIR;$env:PYTHONPATH"
$env:USE_SQLITE = "1"

Write-Host ""
Write-Host "Starting FastAPI Backend Server on http://localhost:8731" -ForegroundColor Green
Write-Host "API Documentation available at http://localhost:8731/docs" -ForegroundColor Yellow
Write-Host ""

Set-Location $HEMARA_DIR
& $PYTHON -m uvicorn api:app --host 0.0.0.0 --port 8731 --reload
