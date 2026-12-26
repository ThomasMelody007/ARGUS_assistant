@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    echo Run INSTALL.bat first.
    exit /b 1
)
.venv\Scripts\python.exe -m PyInstaller --noconfirm --windowed --name ARGUS-Assistant --paths src --collect-data argus_assistant --icon src\argus_assistant\assets\argus-icon.ico scripts\launch.py
if errorlevel 1 exit /b 1
copy /Y scripts\Install-ARGUS.ps1 dist\ARGUS-Assistant\Install-ARGUS.ps1 >nul || exit /b 1
copy /Y scripts\Uninstall-ARGUS.ps1 dist\ARGUS-Assistant\Uninstall-ARGUS.ps1 >nul || exit /b 1
exit /b 0
