@echo off
setlocal enabledelayedexpansion
title Chandu AI Lab - Startup Launcher
cd /d "%~dp0"

set "PORT=8501"

echo ==================================================
echo   Starting Chandu AI Lab...
echo   URL: http://localhost:%PORT%
echo ==================================================
echo.

REM If an older instance is still holding port 8501, stop it cleanly so fresh code loads
for /f "tokens=5" %%a in ('netstat -ano 2^>nul ^| findstr /R /C:":%PORT% .*LISTENING"') do (
    if not "%%a"=="0" (
        echo [INFO] Restarting existing Chandu AI Lab server on port %PORT% ^(PID %%a^)...
        taskkill /PID %%a /F >nul 2>&1
    )
)

REM Brief pause for Windows to release the socket
timeout /t 1 /nobreak >nul

REM Prefer local virtual environment if present
set "PYTHON_EXE=python"
if exist ".venv\Scripts\python.exe" (
    set "PYTHON_EXE=.venv\Scripts\python.exe"
) else if exist "venv\Scripts\python.exe" (
    set "PYTHON_EXE=venv\Scripts\python.exe"
)

REM Launch Streamlit and automatically open in default browser
"%PYTHON_EXE%" -m streamlit run lab_app.py --server.port %PORT% --server.headless false

if errorlevel 1 (
    echo.
    echo [ERROR] Chandu AI Lab stopped with an error.
    echo Make sure Python and dependencies are installed ^(run install_chandu.bat^).
    pause
    exit /b 1
)
