@echo off
cd /d "%~dp0"
python ownbrain.py check || (pause & exit /b 1)
python ownbrain.py
pause
