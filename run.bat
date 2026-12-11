@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    echo First run setup is required. Double-click install_and_run.bat first.
    pause
    exit /b 1
)
".venv\Scripts\python.exe" check_setup.py
if errorlevel 1 (
    echo Run setup_only.bat to finish setup, then start VisionFX again.
    pause
    exit /b 1
)
".venv\Scripts\python.exe" main.py %*
if errorlevel 1 pause
endlocal
