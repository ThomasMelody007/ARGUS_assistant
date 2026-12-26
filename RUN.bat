@echo off
setlocal EnableExtensions DisableDelayedExpansion
cd /d "%~dp0" || goto :failed
if /i "%~1"=="--smoke-test" set "ARGUS_NO_PAUSE=1"
if /i "%~1"=="--no-pause" set "ARGUS_NO_PAUSE=1"
echo ARGUS Assistant - Starting...
if not exist "pyproject.toml" goto :missing_source
if not exist ".argus-logs" (
    mkdir ".argus-logs" || goto :failed
)
if not exist ".venv\Scripts\python.exe" goto :repair
".venv\Scripts\python.exe" -c "import argus_assistant, PySide6.QtWidgets, keyring, psutil, cryptography, pypdf, docx, openpyxl, icalendar" >nul 2>&1
if errorlevel 1 goto :repair
goto :launch
:repair
echo Local environment is missing or incomplete. Installing or repairing it now...
call "%~dp0INSTALL.bat" --no-pause || goto :failed
:launch
echo Launching desktop application...
if /i "%~1"=="--smoke-test" goto :smoke
".venv\Scripts\python.exe" -X faulthandler -m argus_assistant > ".argus-logs\run.log" 2>&1
set "ARGUS_EXIT=%errorlevel%"
goto :result
:smoke
".venv\Scripts\python.exe" -X faulthandler -m argus_assistant --smoke-test > ".argus-logs\run.log" 2>&1
set "ARGUS_EXIT=%errorlevel%"
:result
if "%ARGUS_EXIT%"=="0" exit /b 0
if exist ".argus-logs\run.log" type ".argus-logs\run.log"
echo Application exited with code %ARGUS_EXIT%.
goto :failed
:missing_source
echo ERROR: Extract the complete repository ZIP to a local folder before running ARGUS.
:failed
echo.
echo ARGUS could not start. See the error above and .argus-logs\run.log or install.log if created.
if not defined CI if not defined ARGUS_NO_PAUSE pause
exit /b 1
