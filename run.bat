@echo off
setlocal
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
    echo The virtual environment is missing. Double-click setup.bat first.
    pause
    exit /b 1
)

".venv\Scripts\python.exe" -c "import yaml,sys; c=yaml.safe_load(open('config.yaml',encoding='utf-8')) or {}; sys.exit(0 if c.get('update_ytdlp_on_run', True) else 1)"
if not errorlevel 1 (
    echo Updating yt-dlp...
    ".venv\Scripts\python.exe" -m pip install -U -q yt-dlp
)

rem Link or topic -> finished PehlaClick video (see docs\PLAN.md, Stage 4)
".venv\Scripts\python.exe" autopilot.py %*
echo.
pause
