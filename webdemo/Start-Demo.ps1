param(
    [ValidateRange(1024, 65535)] [int] $Port = 8000
)
$ErrorActionPreference = 'Stop'
$demoPython = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $demoPython)) {
    throw 'Python environment missing. Run .\Setup-Demo.ps1 first.'
}
$demoIndex = Join-Path $PSScriptRoot 'frontend\dist\index.html'
if (-not (Test-Path -LiteralPath $demoIndex)) {
    throw 'Frontend build missing. Run .\Setup-Demo.ps1 first.'
}
$env:PYTHONUTF8 = '1'
Write-Host "SRS Recommendation Lab: http://127.0.0.1:$Port"
Write-Host 'Wait for Application startup complete, then open the URL. Ctrl+C stops the server.'
& $demoPython -m uvicorn backend.app:app --app-dir $PSScriptRoot --host 127.0.0.1 --port $Port
if ($LASTEXITCODE -ne 0) { throw "Server exited with code $LASTEXITCODE" }
