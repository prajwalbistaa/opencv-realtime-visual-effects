@echo off
setlocal
cd /d "%~dp0"
title VisionFX Setup and Launcher

echo.
echo  ========================================
echo       VISIONFX - FIRST TIME SETUP
echo  ========================================
echo.

if not exist ".venv\Scripts\python.exe" (
    echo [1/4] Creating Python virtual environment...
    py -3.12 -m venv .venv 2>nul
    if errorlevel 1 (
        echo Python 3.12 launcher was not found. Trying the default Python...
        python -m venv .venv
        if errorlevel 1 goto :error
    )
) else (
    echo [1/4] Existing virtual environment found.
)

call ".venv\Scripts\activate.bat"
if errorlevel 1 goto :error

echo.
echo [2/4] Updating pip...
python -m pip install --upgrade pip
if errorlevel 1 goto :error

echo.
echo [3/4] Installing VisionFX packages...
python -m pip install -r requirements.txt
if errorlevel 1 goto :error

echo.
echo [4/4] Downloading tracking models and image assets...
python tools\download_assets.py
if errorlevel 1 goto :error

echo.
echo Setup complete. Starting VisionFX...
echo.
python main.py %*
if errorlevel 1 goto :error

goto :end

:error
echo.
echo SETUP OR STARTUP FAILED.
echo Read the error above. Check README.md for troubleshooting.
echo.
pause
exit /b 1

:end
echo.
echo VisionFX has closed.
pause
endlocal
