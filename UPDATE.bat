@echo off
cd /d "%~dp0"
git pull --ff-only || exit /b 1
.venv\Scripts\python.exe -m pip install --upgrade "pip>=26.2,<27" "setuptools>=84.1,<85" || exit /b 1
.venv\Scripts\python.exe -m pip install -e ".[dev]"
