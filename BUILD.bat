@echo off
cd /d "%~dp0"
.venv\Scripts\python.exe -m PyInstaller --noconfirm --windowed --name ARGUS-Assistant --paths src scripts\launch.py
