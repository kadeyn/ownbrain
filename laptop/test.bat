@echo off
cd /d "%~dp0"
set /p FOLDER=Which folder? (press Enter for "Ownbrain build"): 
if "%FOLDER%"=="" set FOLDER=Ownbrain build
python ownbrain.py test "%FOLDER%"
pause
