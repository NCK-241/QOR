@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    py -3 -m venv .venv
    if errorlevel 1 python -m venv .venv
    if errorlevel 1 goto :failed
)
".venv\Scripts\python.exe" -c "import fastapi, uvicorn" >nul 2>&1
if errorlevel 1 (
    ".venv\Scripts\python.exe" -m pip install -r requirements.txt
    if errorlevel 1 goto :failed
)
set "QOR_ADMIN_PASSWORD="
set /p "QOR_ADMIN_PASSWORD=Choose a local admin password (Enter to use reader mode): "
echo Open http://127.0.0.1:8000/ in your browser.
".venv\Scripts\python.exe" -m uvicorn main:app --host 127.0.0.1 --port 8000
if errorlevel 1 goto :failed
exit /b 0
:failed
echo Setup failed. Check that Python 3.10+ is installed and see README.md.
pause
exit /b 1
