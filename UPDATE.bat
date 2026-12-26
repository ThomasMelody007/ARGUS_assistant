@echo off
setlocal EnableExtensions DisableDelayedExpansion
cd /d "%~dp0" || goto :failed
if /i "%~1"=="--no-pause" set "ARGUS_NO_PAUSE=1"
echo ARGUS Assistant - Update source checkout
if not exist ".git" (
    echo UPDATE requires a Git checkout. Download a fresh repository ZIP if using an extracted archive.
    goto :failed
)
where git >nul 2>&1
if errorlevel 1 (
    echo Git is not installed or not on PATH.
    goto :failed
)
git diff --quiet --ignore-submodules -- || (
    echo Tracked files contain local changes. Commit or back them up before updating.
    goto :failed
)
git diff --cached --quiet --ignore-submodules -- || (
    echo Staged changes exist. Commit or back them up before updating.
    goto :failed
)
git pull --ff-only || goto :failed
call "%~dp0INSTALL.bat" --no-pause || goto :failed
echo ARGUS source checkout updated. Personal data and vault keys are unchanged.
if not defined CI if not defined ARGUS_NO_PAUSE pause
exit /b 0
:failed
echo Update failed. No local tracked changes were overwritten. Read the error above.
if not defined CI if not defined ARGUS_NO_PAUSE pause
exit /b 1
