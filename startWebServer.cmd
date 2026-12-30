@echo off
setlocal
set "PYTHONDONTWRITEBYTECODE=1"
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" (
    ".venv\Scripts\python.exe" -m tools.start_web_server %*
) else (
    python -m tools.start_web_server %*
)
if errorlevel 1 pause
