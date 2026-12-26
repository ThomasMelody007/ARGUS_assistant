@echo off
rem Called from the repository root. Keep any incomplete environment as a backup.
setlocal EnableExtensions DisableDelayedExpansion
rem The modern manager must not silently install an interpreter during a probe.
set "PYTHON_MANAGER_AUTOMATIC_INSTALL=false"
set "CHECK=import sys,struct; print('ARGUS_PYTHON_OK') if sys.version_info[:2] in ((3,11),(3,12),(3,13),(3,14)) and struct.calcsize('P') == 8 else sys.exit(1)"
set "PROBE=.argus-logs\python-probe.txt"
set "FOUND_PYTHON="
if not exist ".argus-logs" (
    mkdir ".argus-logs" || goto :venv_failure
)
if not exist ".venv\Scripts\python.exe" goto :prepare
call :probe ".venv\Scripts\python.exe"
if "%errorlevel%"=="0" goto :venv_ready
:prepare
call :preserve_venv
if not "%errorlevel%"=="0" goto :venv_failure
rem Prefer the active PATH Python, including machines without the py launcher.
where python >nul 2>&1
if not "%errorlevel%"=="0" goto :launcher
call :probe python
if not "%errorlevel%"=="0" goto :launcher
set "FOUND_PYTHON=1"
echo Creating local environment using Python on PATH...
call :create_venv python
if "%errorlevel%"=="0" goto :venv_ready
call :preserve_venv
if not "%errorlevel%"=="0" goto :venv_failure
:launcher
where py >nul 2>&1
if not "%errorlevel%"=="0" goto :no_python
for %%V in (3.11 3.12 3.13 3.14) do (
    call :try_launcher %%V
    if not errorlevel 1 goto :venv_ready
    if errorlevel 2 goto :venv_failure
)
goto :no_python
:try_launcher
call :probe py -%~1
if not "%errorlevel%"=="0" exit /b 1
set "FOUND_PYTHON=1"
echo Creating local environment using Python %~1...
call :create_venv py -%~1
if "%errorlevel%"=="0" exit /b 0
echo Python %~1 could not create an environment. Trying the next installed version.
call :preserve_venv
if not "%errorlevel%"=="0" exit /b 2
exit /b 1
:probe
rem Some modern launchers return negative Windows error codes, or success without
rem launching Python. Require both exact zero and proof the Python check ran.
call %* -c "%CHECK%" > "%PROBE%" 2>&1
if not "%errorlevel%"=="0" exit /b 1
findstr /x /l /c:"ARGUS_PYTHON_OK" "%PROBE%" >nul 2>&1
if not "%errorlevel%"=="0" exit /b 1
exit /b 0
:create_venv
call %* -m venv ".venv"
if not "%errorlevel%"=="0" exit /b 1
if not exist ".venv\Scripts\python.exe" exit /b 1
call :probe ".venv\Scripts\python.exe"
exit /b %errorlevel%
:preserve_venv
if not exist ".venv" exit /b 0
echo Existing environment is incomplete or unsupported. Keeping it as a backup.
ren ".venv" ".venv-broken-%RANDOM%-%RANDOM%"
if not "%errorlevel%"=="0" exit /b 1
exit /b 0
:venv_ready
".venv\Scripts\python.exe" -m pip --version >nul 2>&1
if not "%errorlevel%"=="0" (
    echo Repairing pip in the local environment...
    ".venv\Scripts\python.exe" -m ensurepip --upgrade || goto :venv_failure
)
exit /b 0
:no_python
if defined FOUND_PYTHON goto :venv_failure
echo ERROR: No compatible 64-bit Python 3.11-3.14 installation was found.
echo If you have the Python install manager, open Command Prompt and run: py install 3.11
echo Otherwise install 64-bit Python from https://www.python.org/downloads/windows/ and enable Add Python to PATH.
echo Then close this window and run INSTALL.bat again.
exit /b 1
:venv_failure
echo ERROR: Could not create or repair the local Python environment.
echo Extract the full repository to a writable local folder and ensure Python is installed correctly.
exit /b 1
