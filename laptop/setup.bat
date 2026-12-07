@echo off
setlocal
cd /d "%~dp0"
echo === Ownbrain setup ===
echo.
where python >nul 2>nul
if errorlevel 1 (
  echo Python is not installed. Install Python 3.11 or newer from https://www.python.org/downloads/
  echo During setup, tick "Add python.exe to PATH". Then run this file again.
  pause & exit /b 1
)
python --version
echo Installing the requests package...
python -m pip install --quiet --upgrade requests
if errorlevel 1 ( echo Could not install requests. & pause & exit /b 1 )
where ollama >nul 2>nul
if errorlevel 1 (
  echo.
  echo Ollama is not installed. Download it from https://ollama.com/download/windows
  echo Install it, then run this file again.
  pause & exit /b 1
)
echo Downloading the AI model (about 2 GB, one time only)...
ollama pull llama3.2:3b
if errorlevel 1 ( echo The download failed. Check your internet and try again. & pause & exit /b 1 )
echo.
python ownbrain.py check
echo.
echo Setup done. Double-click start.bat to open Ownbrain.
pause
