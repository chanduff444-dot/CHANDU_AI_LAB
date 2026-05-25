@echo off
setlocal
cd /d "%~dp0"
echo Starting Chandu AI Lab first-system setup...
python install_chandu.py
if errorlevel 1 (
    echo.
    echo Setup ended with an error. Read the message above, fix it, then run this file again.
    pause
    exit /b 1
)
echo.
echo Setup finished. Run:
echo streamlit run lab_app.py
pause
