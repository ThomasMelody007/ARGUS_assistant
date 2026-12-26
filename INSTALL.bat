@echo off
cd /d "%~dp0"
py -3.11 -m venv .venv || exit /b 1
.venv\Scripts\python.exe -m pip install -e ".[dev]" || exit /b 1
