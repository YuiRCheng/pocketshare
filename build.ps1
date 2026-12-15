# Builds dist\PocketShare.exe as a single-file windowless exe with PyInstaller.
# Requires: Python 3.9+ with tkinter (standard on python.org installers) and PyInstaller
#   pip install pyinstaller
#
# Usage:
#   powershell -ExecutionPolicy Bypass -File .\build.ps1

$ErrorActionPreference = 'Stop'

$root   = Split-Path -Parent $MyInvocation.MyCommand.Path
$script = Join-Path $root 'app.pyw'
$icon   = Join-Path $root 'app.ico'
$icons  = Join-Path $root 'icons'
$dist   = Join-Path $root 'dist'
$tmp    = Join-Path $root 'build_tmp'

Set-Location $root

python -m PyInstaller --noconfirm --clean --onefile --noconsole `
    --name PocketShare `
    --icon $icon `
    --add-data "$icons;icons" `
    --distpath $dist `
    --workpath $tmp `
    --specpath $tmp `
    $script
if ($LASTEXITCODE -ne 0) { throw "PyInstaller failed with exit code $LASTEXITCODE" }
Remove-Item -LiteralPath $tmp -Recurse -Force -ErrorAction SilentlyContinue
Write-Host ("Built: " + (Join-Path $dist 'PocketShare.exe'))
