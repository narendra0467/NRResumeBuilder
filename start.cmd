@echo off
rem Starts NR Resume Builder in the background (if it is not running), waits until it answers, then opens it.
cd /d "%~dp0"
powershell -NoProfile -Command "$up = { [bool](Get-NetTCPConnection -LocalPort 5100 -State Listen -ErrorAction SilentlyContinue) }; if (-not (& $up)) { Start-Process -FilePath '.venv\Scripts\pythonw.exe' -ArgumentList 'server.py' -WorkingDirectory '%~dp0' -WindowStyle Hidden; for ($i = 0; $i -lt 40 -and -not (& $up); $i++) { Start-Sleep -Milliseconds 500 } }"
start "" "http://127.0.0.1:5100/"
