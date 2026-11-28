@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    echo The virtual environment is missing. Double-click setup.bat first.
    pause
    exit /b 1
)
set "TOPIC="
set /p "TOPIC=Type a topic for the video (e.g. AI chatbot for restaurants): "
if "%TOPIC%"=="" exit /b 0
".venv\Scripts\python.exe" autopilot.py "%TOPIC%" %*
echo.
pause
