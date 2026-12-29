$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
$python = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
if (!(Test-Path $python)) {
    python -m venv .venv
    if ($LASTEXITCODE) { throw 'Install 64-bit Python 3.11 first.' }
}
& $python -m pip install -r requirements-desktop.txt
if ($LASTEXITCODE) { throw 'Dependency installation failed.' }
& $python -m PyInstaller --noconfirm --onefile --windowed --noupx --name 'ZJUT APP' --icon 'static/zjut.ico' --add-data 'static:static' --add-data 'templates:templates' --add-data 'schema.sql:.' --add-data 'campus.sql:.' --copy-metadata PySide6_Essentials --copy-metadata PySide6_WebEngine --copy-metadata shiboken6 desktop.py
if ($LASTEXITCODE) { throw 'Desktop build failed.' }
Write-Output "Built $PSScriptRoot\dist\ZJUT APP.exe"
