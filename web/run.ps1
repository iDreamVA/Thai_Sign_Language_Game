$ErrorActionPreference = 'Stop'
$appPython = Join-Path $PSScriptRoot '..\webcam_demo\.venv\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $appPython)) {
    throw 'ไม่พบ webcam_demo\.venv ให้ติดตั้งตาม README.md ก่อน'
}
$env:PYTHONIOENCODING = 'utf-8'
$env:PYTHONDONTWRITEBYTECODE = '1'
& $appPython (Join-Path $PSScriptRoot 'server.py') @args
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
