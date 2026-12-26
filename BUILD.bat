@echo off
setlocal EnableExtensions DisableDelayedExpansion
cd /d "%~dp0" || goto :failed
if /i "%~1"=="--no-pause" set "ARGUS_NO_PAUSE=1"
echo ARGUS Assistant - Build portable application
if not exist ".venv\Scripts\python.exe" goto :repair
".venv\Scripts\python.exe" -c "import argus_assistant, PyInstaller, PySide6.QtWidgets" >nul 2>&1
if errorlevel 1 goto :repair
goto :build
:repair
call "%~dp0INSTALL.bat" --no-pause || goto :failed
:build
".venv\Scripts\python.exe" -m PyInstaller --noconfirm --windowed --name ARGUS-Assistant --paths src --collect-data argus_assistant --icon src\argus_assistant\assets\argus-icon.ico scripts\launch.py || goto :failed
copy /Y scripts\Install-ARGUS.ps1 dist\ARGUS-Assistant\Install-ARGUS.ps1 >nul || goto :failed
copy /Y scripts\Uninstall-ARGUS.ps1 dist\ARGUS-Assistant\Uninstall-ARGUS.ps1 >nul || goto :failed
echo Build complete: dist\ARGUS-Assistant\ARGUS-Assistant.exe
if not defined CI if not defined ARGUS_NO_PAUSE pause
exit /b 0
:failed
echo ERROR: Build failed. Read the output above and check the installation log if dependencies could not be installed.
if not defined CI if not defined ARGUS_NO_PAUSE pause
exit /b 1
