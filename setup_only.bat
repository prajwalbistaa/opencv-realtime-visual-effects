@echo off
setlocal
cd /d "%~dp0"
title VisionFX Setup
if not exist ".venv\Scripts\python.exe" (
    py -3.12 -m venv .venv 2>nul
    if errorlevel 1 python -m venv .venv
    if errorlevel 1 goto :error
)
call ".venv\Scripts\activate.bat"
if errorlevel 1 goto :error
python -m pip install --upgrade pip
if errorlevel 1 goto :error
python -m pip install -r requirements.txt
if errorlevel 1 goto :error
python tools\download_assets.py
if errorlevel 1 goto :error
python check_setup.py
if errorlevel 1 goto :error
echo.
echo Setup complete. Start VisionFX with run.bat.
pause
goto :end

:error
echo.
echo SETUP FAILED. Read the error above and check README.md for troubleshooting.
pause

:end
endlocal
