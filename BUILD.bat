@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    echo Run INSTALL.bat first.
    exit /b 1
)
.venv\Scripts\python.exe -m PyInstaller --noconfirm --windowed --name ARGUS-Assistant --paths src scripts\launch.py
exit /b %errorlevel%
