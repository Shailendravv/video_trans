@echo off
setlocal
cd /d "%~dp0"
echo === Link-to-Transcript Pipeline: one-time setup ===
echo Project folder: %CD%
echo.

set "PY="
py -3.11 --version >nul 2>&1 && set "PY=py -3.11"
if not defined PY (
    python --version >nul 2>&1 && set "PY=python"
)
if not defined PY (
    echo ERROR: Python 3.11 not found. Install it from https://www.python.org/downloads/
    goto :end
)
echo Using Python: %PY%

if not exist ".venv\Scripts\python.exe" (
    echo Creating virtual environment in .venv ...
    %PY% -m venv .venv || goto :fail
)

echo Upgrading pip...
".venv\Scripts\python.exe" -m pip install -U pip || goto :fail
echo Installing packages (PyTorch is large, this can take several minutes)...
".venv\Scripts\python.exe" -m pip install -r requirements.txt || goto :fail

where nvidia-smi >nul 2>&1
if not errorlevel 1 (
    echo NVIDIA GPU found. Installing the CUDA build of PyTorch so Whisper runs on the GPU...
    ".venv\Scripts\python.exe" -m pip install --upgrade --force-reinstall --no-deps torch --index-url https://download.pytorch.org/whl/cu130 || goto :fail
)
".venv\Scripts\python.exe" -c "import torch; print('PyTorch', torch.__version__, '- GPU:', torch.cuda.get_device_name(0) if torch.cuda.is_available() else 'none, using CPU')"

echo.
where ffmpeg >nul 2>&1
if errorlevel 1 (
    echo WARNING: ffmpeg is not on PATH. Install it with:  winget install Gyan.FFmpeg
) else (
    echo ffmpeg found.
)

echo.
echo Preparing Whisper model in the models folder...
".venv\Scripts\python.exe" pipeline.py --download-model || goto :fail

echo.
echo Verifying imports...
".venv\Scripts\python.exe" -c "import whisper, yt_dlp, indic_transliteration, yaml; print('All imports OK')" || goto :fail

echo.
echo === Setup complete. Double-click run.bat to transcribe a link. ===
goto :end

:fail
echo.
echo === Setup FAILED. See the messages above. ===

:end
pause
