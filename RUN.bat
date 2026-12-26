@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    echo Run INSTALL.bat first.
    exit /b 1
)
.venv\Scripts\python.exe -m argus_assistant %*
exit /b %errorlevel%
