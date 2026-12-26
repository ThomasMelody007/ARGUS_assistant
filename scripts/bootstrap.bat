@echo off
rem Called from the repository root. Do not delete personal data or vault keys.
setlocal EnableExtensions DisableDelayedExpansion
set "CHECK=import sys,struct; raise SystemExit(not (sys.version_info[:2] in ((3,11),(3,12),(3,13),(3,14)) and struct.calcsize('P') == 8))"
if exist ".venv\Scripts\python.exe" (
    ".venv\Scripts\python.exe" -c "%CHECK%" >nul 2>&1
    if not errorlevel 1 goto :venv_ready
)
if exist ".venv" (
    echo Existing environment is incomplete or unsupported. Keeping it as a backup.
    ren ".venv" ".venv-broken-%RANDOM%-%RANDOM%" || goto :venv_failure
)
rem Prefer the active PATH Python, including machines without the py launcher.
where python >nul 2>&1
if not errorlevel 1 (
    python -c "%CHECK%" >nul 2>&1
    if not errorlevel 1 goto :path_python
)
where py >nul 2>&1
if errorlevel 1 goto :no_python
for %%V in (3.11 3.12 3.13 3.14) do (
    py -%%V -c "%CHECK%" >nul 2>&1
    if not errorlevel 1 (
        echo Creating local environment using Python %%V...
        py -%%V -m venv ".venv" || goto :venv_failure
        goto :venv_ready
    )
)
goto :no_python
:path_python
echo Creating local environment using Python on PATH...
python -m venv ".venv" || goto :venv_failure
:venv_ready
".venv\Scripts\python.exe" -c "%CHECK%" || goto :venv_failure
".venv\Scripts\python.exe" -m pip --version >nul 2>&1
if errorlevel 1 (
    echo Repairing pip in the local environment...
    ".venv\Scripts\python.exe" -m ensurepip --upgrade || goto :venv_failure
)
exit /b 0
:no_python
echo ERROR: No compatible 64-bit Python 3.11-3.14 installation was found.
echo Install 64-bit Python from https://www.python.org/downloads/windows/ and enable Add Python to PATH.
echo Then close this window and run INSTALL.bat again.
exit /b 1
:venv_failure
echo ERROR: Could not create or repair the local Python environment.
echo Extract the full repository to a writable local folder and ensure Python is installed correctly.
exit /b 1
