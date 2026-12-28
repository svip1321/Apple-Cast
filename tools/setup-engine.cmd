@echo off
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0setup-engine.ps1"
if errorlevel 1 (
    echo UxPlay setup failed. See the output above.
    pause
    exit /b 1
)
echo UxPlay is ready. Open main.pyw.
pause
