@echo off
setlocal EnableExtensions DisableDelayedExpansion
cd /d "%~dp0" || goto :failed
if /i "%~1"=="--no-pause" set "ARGUS_NO_PAUSE=1"
echo ========================================
echo ARGUS Assistant - Install or repair
echo ========================================
if not exist "pyproject.toml" goto :missing_source
if not exist "scripts\bootstrap.bat" goto :missing_source
if not exist ".argus-logs" (
    mkdir ".argus-logs" || goto :failed
)
call "scripts\bootstrap.bat" || goto :failed
echo Installing dependencies. This can take several minutes on the first run.
".venv\Scripts\python.exe" -m pip --log ".argus-logs\install.log" install --upgrade "pip>=26.2,<27" "setuptools>=84.1,<85" || goto :failed
".venv\Scripts\python.exe" -m pip --log ".argus-logs\install.log" install -e ".[dev]" || goto :failed
".venv\Scripts\python.exe" -m pip check || goto :failed
echo.
echo Installation complete. Double-click RUN.bat to launch ARGUS Assistant.
if not defined CI if not defined ARGUS_NO_PAUSE pause
exit /b 0
:missing_source
echo ERROR: The source folder is incomplete. Extract the entire repository ZIP before running this file.
:failed
echo.
echo Installation failed. Read the error above; dependency installation details are in .argus-logs\install.log if created.
echo No personal ARGUS data or credential keys were removed.
if not defined CI if not defined ARGUS_NO_PAUSE pause
exit /b 1
