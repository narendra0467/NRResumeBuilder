@echo off
rem Stops NR Resume Builder (whatever is listening on port 5100 from this folder's Python).
powershell -NoProfile -Command "$c = Get-NetTCPConnection -LocalPort 5100 -State Listen -ErrorAction SilentlyContinue; if ($c) { $c | ForEach-Object { Stop-Process -Id $_.OwningProcess -Force }; 'NR Resume Builder stopped.' } else { 'NR Resume Builder was not running.' }"
timeout /t 2 >nul
