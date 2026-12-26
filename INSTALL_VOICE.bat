@echo off
setlocal EnableExtensions DisableDelayedExpansion
cd /d "%~dp0" || goto :failed
if /i "%~1"=="--no-pause" set "ARGUS_NO_PAUSE=1"
echo ========================================
echo ARGUS Assistant - Optional offline voice setup
echo ========================================
call "%~dp0INSTALL.bat" --no-pause || goto :failed
echo Installing optional offline voice dependencies. This requires internet access for package installation.
".venv\Scripts\python.exe" -m pip --log ".argus-logs\voice-install.log" install -e ".[voice]" || goto :failed
".venv\Scripts\python.exe" -m pip check || goto :failed
".venv\Scripts\python.exe" -c "import sounddevice, vosk" || goto :failed
echo Voice dependencies installed. Open RUN.bat and select your extracted local Vosk model.
echo No microphone capture or model download was performed.
if not defined CI if not defined ARGUS_NO_PAUSE pause
exit /b 0
:failed
echo Voice setup failed. See the error above and .argus-logs\voice-install.log if created.
echo Existing encrypted records and credentials were preserved.
if not defined CI if not defined ARGUS_NO_PAUSE pause
exit /b 1
