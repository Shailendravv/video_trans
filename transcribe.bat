@echo off
setlocal
cd /d "%~dp0"
rem Old run.bat behaviour: link -> transcript + ad script only, no video.
if not exist ".venv\Scripts\python.exe" (
    echo The virtual environment is missing. Double-click setup.bat first.
    pause
    exit /b 1
)
".venv\Scripts\python.exe" -m pip install -U -q yt-dlp
".venv\Scripts\python.exe" pipeline.py %*
echo.
pause
