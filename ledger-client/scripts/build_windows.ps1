Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
Set-Location (Join-Path $PSScriptRoot '..')
python -m pip install -U pyinstaller
pyinstaller --noconfirm packaging/pyinstaller_windows.spec
Write-Host ""
Write-Host "Build complete."
Write-Host "Output: dist/MeshtasticDisasterOps.exe"
