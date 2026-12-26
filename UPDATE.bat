@echo off
cd /d "%~dp0"
git pull --ff-only || exit /b 1
.venv\Scripts\python.exe -m pip install -e ".[dev]"
