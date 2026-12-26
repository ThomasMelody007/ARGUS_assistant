# Voice setup

Run INSTALL.bat first, then install optional voice dependencies:
```
.venv\Scripts\python.exe -m pip install -e ".[voice]"
```
Install and extract a compatible Vosk speech model from https://alphacephei.com/vosk/models and select the extracted folder. ARGUS records only when requested, for at most 15 seconds, and retains the recognized text in the voice page. It does not run an always-listening microphone. Speech output uses the Windows SAPI voice engine through Qt if available. The voice page does not automatically send transcripts to AI; use the chat handoff and review before sending.

Real microphone, speaker, Vosk model and SAPI voice checks require a supported Windows machine.
