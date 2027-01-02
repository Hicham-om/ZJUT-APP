param([switch]$IncludeFounder)
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
$python = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
if (!(Test-Path $python)) {
    python -m venv .venv
    if ($LASTEXITCODE) { throw 'Install 64-bit Python 3.11 first.' }
}
& $python -m pip install -r requirements-desktop.txt
if ($LASTEXITCODE) { throw 'Dependency installation failed.' }
if (Test-Path '.dev/cargo/bin/rustc.exe') {
    $env:RUSTUP_HOME = "$PSScriptRoot\.dev\rustup"
    $env:CARGO_HOME = "$PSScriptRoot\.dev\cargo"
    $env:PATH = "$env:CARGO_HOME\bin;$env:PATH"
}
rustc.exe --edition=2021 --crate-type cdylib -O -C target-feature=+crt-static native/matchmaking.rs -o matchmaking.dll
if ($LASTEXITCODE) { throw 'Native build failed.' }
$extra = @()
if ($IncludeFounder) {
    if (!(Test-Path -LiteralPath '.dev/founder.json' -PathType Leaf)) {
        throw 'Run configure_founder.py before building a private founder copy.'
    }
    Write-Warning 'This build contains a founder verifier. Keep it private.'
    $extra = @('--add-data', '.dev/founder.json:.')
}
& $python -m PyInstaller --noconfirm --onefile --windowed --noupx --name 'ZJUT APP' --icon 'static/zjut.ico' --add-data 'lessons:lessons' --add-data 'static:static' --add-data 'templates:templates' --add-data 'schema.sql:.' --add-data 'campus.sql:.' --add-binary 'matchmaking.dll:.' @extra --copy-metadata PySide6_Essentials --copy-metadata PySide6_WebEngine --copy-metadata shiboken6 desktop.py
if ($LASTEXITCODE) { throw 'Desktop build failed.' }
Write-Output "Built $PSScriptRoot\dist\ZJUT APP.exe"

