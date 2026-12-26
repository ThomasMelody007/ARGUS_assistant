@echo off
cd /d "%~dp0"
if not exist ".git" (
    echo UPDATE requires a Git checkout. Download a fresh build if using an extracted ZIP.
    exit /b 1
)
if not exist ".venv\Scripts\python.exe" (
    echo Run INSTALL.bat before updating the source checkout.
    exit /b 1
)
git diff --quiet --ignore-submodules -- || (
    echo Tracked files contain local changes. Commit or back them up before updating.
    exit /b 1
)
git diff --cached --quiet --ignore-submodules -- || (
    echo Staged changes exist. Commit or back them up before updating.
    exit /b 1
)
git pull --ff-only || exit /b 1
.venv\Scripts\python.exe -m pip install --upgrade "pip>=26.2,<27" "setuptools>=84.1,<85" || exit /b 1
.venv\Scripts\python.exe -m pip install -e ".[dev]" || exit /b 1
echo ARGUS source checkout updated. Personal data and vault keys are unchanged.
exit /b 0
