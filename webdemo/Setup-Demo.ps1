param([string] $PythonPath = '')
$ErrorActionPreference = 'Stop'
$demoEnv = Join-Path $PSScriptRoot '.venv'
$demoPython = Join-Path $demoEnv 'Scripts\python.exe'
$env:PYTHONUTF8 = '1'

if (-not (Test-Path -LiteralPath $demoPython)) {
    if (-not $PythonPath) {
        $demoCandidate = Join-Path $env:LOCALAPPDATA 'Programs\Python\Python313\python.exe'
        if (Test-Path -LiteralPath $demoCandidate) { $PythonPath = $demoCandidate }
        else { throw 'Pass -PythonPath with the path to CPython 3.11+ (not MSYS Python).' }
    }
    # Reuse installed PyTorch when available; package writes remain inside .venv.
    & $PythonPath -m venv --system-site-packages $demoEnv
    if ($LASTEXITCODE -ne 0) { throw 'Could not create Python environment.' }
}

& $demoPython -m pip install -r (Join-Path $PSScriptRoot 'backend\requirements.txt')
if ($LASTEXITCODE -ne 0) { throw 'Python dependency installation failed.' }

if (-not (Get-Command npm.cmd -ErrorAction SilentlyContinue)) {
    throw 'Node.js and npm are required. Install Node.js 22+ then rerun this script.'
}
Push-Location (Join-Path $PSScriptRoot 'frontend')
try {
    if (Test-Path -LiteralPath 'package-lock.json') { npm.cmd ci --no-audit --no-fund }
    else { npm.cmd install --no-audit --no-fund }
    if ($LASTEXITCODE -ne 0) { throw 'Frontend dependency installation failed.' }
    npm.cmd run build
    if ($LASTEXITCODE -ne 0) { throw 'Frontend build failed.' }
} finally { Pop-Location }

Write-Host 'Setup finished. Run .\Start-Demo.ps1 to start the local demo.'
