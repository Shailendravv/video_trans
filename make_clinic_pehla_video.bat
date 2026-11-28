@echo off
setlocal
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
    echo The virtual environment is missing. Double-click setup.bat first.
    pause
    exit /b 1
)
if not exist "video\node_modules" (
    echo Installing video tools ^(one time^)...
    pushd video
    call npm install --no-audit --no-fund || (popd & pause & exit /b 1)
    popd
)

echo === Step 1/2: voiceover ===
".venv\Scripts\python.exe" voice.py clinic_pehla || (pause & exit /b 1)

echo === Step 2/2: rendering video ===
pushd video
call npx remotion render ClinicPehla out\clinic_pehlaclick.mp4
popd

echo.
echo Done: video\out\clinic_pehlaclick.mp4
pause
