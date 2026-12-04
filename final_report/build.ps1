$ErrorActionPreference = 'Stop'
$compiler = Join-Path $PSScriptRoot '..\webdemo\runtime\tectonic\tectonic.exe'
if (-not (Test-Path -LiteralPath $compiler)) {
    $installed = Get-Command tectonic -ErrorAction SilentlyContinue
    if ($null -eq $installed) {
        throw 'Tectonic is unavailable. See README_WEBDEMO.md for XeLaTeX build instructions.'
    }
    $compiler = $installed.Source
}
Push-Location -LiteralPath $PSScriptRoot
try {
    # Windows PowerShell can treat native stderr warnings as terminating errors.
    # Tectonic's exit code, rather than warning output, determines build success.
    $ErrorActionPreference = 'Continue'
    & $compiler main.tex --keep-logs --keep-intermediates 2>&1 | ForEach-Object { "$_" }
    $buildExitCode = $LASTEXITCODE
    $ErrorActionPreference = 'Stop'
    if ($buildExitCode -ne 0) { throw "LaTeX build failed (exit $buildExitCode). Read main.log." }
    Write-Host 'Built main.pdf successfully.'
} finally {
    Pop-Location
}
