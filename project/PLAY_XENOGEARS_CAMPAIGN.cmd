@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo The project's Python environment is missing.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" project.py play campaign %*
if errorlevel 1 pause
