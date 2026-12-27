# Voice setup

For the source version, double-click INSTALL_VOICE.bat. It installs/repairs the base environment, installs the optional voice packages, verifies imports and writes .argus-logs/voice-install.log. Alternatively run INSTALL.bat first, then install optional voice dependencies:
```
.venv\Scripts\python.exe -m pip install -e ".[voice]"
```
Install and extract a compatible Vosk speech model from https://alphacephei.com/vosk/models and select the extracted folder. Detect microphones and choose a supported 16 kHz mono input; enumeration does not record. ARGUS records only when requested, via Record or Hold to talk, for at most 15 seconds, and retains the recognized text in the voice page. It does not run an always-listening microphone. The optional wake-phrase button opens a separately approved local listening session of at most 60 seconds (default “Hey ARGUS”; configurable two-to-five-word English phrase). On a complete phrase match, it accepts a question in that utterance or the next ten seconds, then stops and presents a reviewable transcript. It never automatically submits or restarts. Speech output uses the Windows SAPI voice engine through Qt if available. The voice page does not automatically send transcripts to AI; review the text and use the explicit local AI question button or the chat handoff. A completed local response can be loaded and spoken explicitly. Locking the workspace cancels audio and stops playback; unlocking does not resume recording. The default packaged build does not include optional voice packages unless a voice-enabled build is separately verified.

Real microphone, speaker, Vosk model and SAPI voice checks require a supported Windows machine.

Actual optional-package install, audio-device enumeration without capture and seven voice regression tests passed in [52012853407](https://github.com/ThomasMelody007/ARGUS_assistant/actions/runs/52012853407) on 26 December 2026. Hold-to-talk release/cancellation also passed in the full 177-test Windows build [52012646129](https://github.com/ThomasMelody007/ARGUS_assistant/actions/runs/52012646129). A physical microphone, local model and actual speaker remain necessary for real-user acceptance.

The voice page includes animated activity (not a measured level), plus a fixed-command review button for “Open Notepad”, “Open Calculator” and “Open Task Manager”. Review navigates to the existing Windows utility control; launching requires its normal separate approval. Arbitrary speech-to-shell execution is not supported.

## Bounded conversation

Choose the Vosk model and microphone, configure your wake phrase, and open
**Start bounded local voice conversation**. Enter an already-installed local
Ollama model and confirm its cloud features are disabled. Explicit approval
allows up to three wake-activated questions; each listen lasts at most 60
seconds. A stop phrase after the wake phrase ends the session. Optional SAPI
speech must finish before the microphone is re-armed; unavailable or
unconfirmed speech ends the session. Stop, privacy lock or dialog closure
cancels work, without initiating further listening. This is not an
always-on assistant, and the separate transient conversation is not archived.
Real microphone, wake and speaker acceptance is still needed.

Settings → Microphone and image privacy controls new microphone requests.
Disabling the master permission cancels/discards pending recognition and
closes the bounded conversation. Enabling it does not start recording.
Selected WAV transcription remains available. The activity display shows
ARGUS operations, not hardware state or activity by other programs.
