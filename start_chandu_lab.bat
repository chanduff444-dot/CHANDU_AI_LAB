@echo off
setlocal
title Chandu AI Lab - Startup Launcher
cd /d "%~dp0"

echo ==================================================
echo   Starting Chandu AI Lab...
echo   URL: http://localhost:8501
echo ==================================================
echo.

REM Prefer local virtual environment if present
set "PYTHON_EXE=python"
if exist ".venv\Scripts\python.exe" (
    set "PYTHON_EXE=.venv\Scripts\python.exe"
) else if exist "venv\Scripts\python.exe" (
    set "PYTHON_EXE=venv\Scripts\python.exe"
)

REM Launch Streamlit and automatically open in default browser
"%PYTHON_EXE%" -m streamlit run lab_app.py --server.port 8501 --server.headless false

if errorlevel 1 (
    echo.
    echo [ERROR] Chandu AI Lab stopped with an error.
    echo Make sure Python and dependencies are installed ^(run install_chandu.bat^).
    pause
    exit /b 1
)
