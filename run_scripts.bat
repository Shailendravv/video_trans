@echo off
setlocal
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
    echo The virtual environment is missing. Double-click setup.bat first.
    pause
    exit /b 1
)

".venv\Scripts\python.exe" pipeline.py --scripts-only %*
echo.
pause
