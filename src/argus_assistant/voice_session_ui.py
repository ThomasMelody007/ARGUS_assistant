"""User-initiated, three-turn local voice session; re-arm only after speech ends."""
from threading import Event
import time
from PySide6.QtCore import QTimer,Qt
from PySide6.QtWidgets import (QCheckBox,QDialog,QLabel,QLineEdit,QMessageBox,
                               QPlainTextEdit,QPushButton,QVBoxLayout)
from .ai import Ollama
from .voice_visual import VoiceCore
from .voice import listen_for_wake
from .voice_session import answer_question


class VoiceSessionDialog(QDialog):
    def __init__(self,runtime,model_dir,phrase,device,parent=None,provider=None):
        super().__init__(parent)
        self.runtime,self.model_dir,self.phrase,self.device=runtime,model_dir,phrase,device
        self.provider=provider or Ollama()
        self.future=None
        self.cancel=Event()
        self.history=[]
        self.phase="idle"
        self.speaker=None
        self.setWindowTitle("ARGUS · Local voice conversation")
        self.resize(570,460)
        layout=QVBoxLayout(self)
        self.status=QLabel(f"Up to three turns; say “{phrase}” before each question. Each listening window lasts at most 60 seconds. No tools or commands are executed.")
        self.status.setWordWrap(True)
        self.status.setTextFormat(Qt.TextFormat.PlainText)
        layout.addWidget(self.status)
        self.core=VoiceCore()
        layout.addWidget(self.core)
        self.model=QLineEdit()
        self.model.setPlaceholderText("Installed local Ollama model ID")
        layout.addWidget(self.model)
        self.consent=QCheckBox("I have disabled Ollama cloud features")
        layout.addWidget(self.consent)
        self.spoken=QCheckBox("Speak replies with Windows SAPI")
        self.spoken.setChecked(True)
        layout.addWidget(self.spoken)
        self.start_button=QPushButton("Approve and start three-turn conversation")
        self.start_button.clicked.connect(self.start)
        layout.addWidget(self.start_button)
        self.stop_button=QPushButton("Stop session / microphone / speech")
        self.stop_button.clicked.connect(self.stop)
        self.stop_button.setEnabled(False)
        layout.addWidget(self.stop_button)
        self.transcript=QPlainTextEdit()
        self.transcript.setReadOnly(True)
        layout.addWidget(self.transcript,1)
        self.timer=QTimer(self)
        self.timer.setInterval(150)
        self.timer.timeout.connect(self.poll)

    def start(self):
        if self.future is not None or self.phase!="idle":return
        model=self.model.text().strip()
        if not model or not self.consent.isChecked():
            self.status.setText("Enter an installed local model and confirm local-only processing.")
            return
        if QMessageBox.question(self,"Approve bounded voice session","Allow up to three wake-activated questions to be sent automatically to the selected loopback AI? Each wake window is limited to 60 seconds. No audio recording is saved. Stop at any time.",QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No,QMessageBox.StandardButton.No)!=QMessageBox.StandardButton.Yes:return
        self.cancel=Event()
        self.history=[]
        self.transcript.clear()
        self.active_model=model
        self.use_speech=self.spoken.isChecked()
        self.phase="checking"
        self.core.set_phase("thinking")
        self.status.setText("Checking installed local model before opening microphone…")
        self.start_button.setEnabled(False)
        self.stop_button.setEnabled(True)
        self.model.setEnabled(False)
        self.consent.setEnabled(False)
        self.spoken.setEnabled(False)
        self.future=self.runtime.tasks.submit(self.provider.models)
        self.timer.start()

    def listen(self):
        if not self.runtime.config.microphone_allowed():
            self.finish("Microphone permission disabled; session stopped.")
            return
        if self.cancel.is_set() or len(self.history)>=6:
            self.finish("Session finished · microphone off.")
            return
        self.phase="listening"
        self.core.set_phase("recognition")
        self.status.setText(f"Listening locally · turn {len(self.history)//2+1}/3 · say {self.phrase} followed by a question.")
        self.future=self.runtime.tasks.submit(listen_for_wake,self.model_dir,self.phrase,self.cancel,device=self.device)

    def poll(self):
        if self.future is None:
            if self.phase=="speaking" and self.speaker is not None:
                state=getattr(self.speaker.state(),"name","")
                if state in ("Speaking","Synthesizing"):self.speech_active=True
                if state=="Ready" and self.speech_active:self.listen()
                elif state=="Error" or time.monotonic()-self.speech_started>120 or (not self.speech_active and time.monotonic()-self.speech_started>5):
                    self.finish("Speech output not confirmed complete; session stopped.")
            return
        if not self.future.done():return
        future,self.future=self.future,None
        try:
            result=future.result()
            if self.cancel.is_set():
                self.finish("Voice session stopped · microphone off.")
                return
            if self.phase=="checking":
                if self.active_model not in result:
                    self.finish("Selected local model is not installed.")
                else:
                    if self.use_speech:
                        from PySide6.QtTextToSpeech import QTextToSpeech
                        if "sapi" not in QTextToSpeech.availableEngines():
                            self.finish("Windows SAPI unavailable. Disable spoken replies and restart.")
                            return
                        self.speaker=QTextToSpeech("sapi",self)
                        self.speaker.stateChanged.connect(self.speech_state)
                        if not self.speaker.availableVoices():
                            self.finish("No Windows speech voices available. Disable spoken replies and restart.")
                            return
                    self.listen()
            elif self.phase=="listening":
                if not result or result.strip().casefold() in {"stop session","end session","stop conversation"}:
                    self.finish("No further question or stop phrase · microphone off.")
                    return
                self.phase="thinking"
                self.core.set_phase("thinking")
                self.status.setText("Microphone off · generating local answer…")
                self.future=self.runtime.tasks.submit(answer_question,self.provider,self.active_model,self.history,result,self.cancel)
            elif self.phase=="thinking":
                self.history=result
                self.transcript.setPlainText("\n\n".join(("You: " if r["role"]=="user" else "ARGUS: ")+r["content"] for r in result))
                if self.use_speech:
                    self.phase="speaking"
                    self.core.set_phase("speaking")
                    self.status.setText("Speaking locally · microphone off.")
                    self.speech_active=False
                    self.speech_started=time.monotonic()
                    self.speaker.say(self.history[-1]["content"])
                else:self.listen()
        except Exception:
            self.finish("Voice session unavailable or interrupted. Check local model, microphone and speech dependencies.")

    def speech_state(self,state):
        if self.phase=="speaking" and getattr(state,"name","") in ("Speaking","Synthesizing"):
            self.speech_active=True

    def stop(self):
        self.cancel.set()
        self.core.set_phase("stopping")
        if self.speaker is not None:self.speaker.stop()
        if self.future is None:self.finish("Voice session stopped · microphone off.")
        else:self.status.setText("Stopping current operation…")

    def finish(self,message):
        self.cancel.set()
        self.phase="idle"
        self.core.set_phase("idle")
        self.timer.stop()
        if self.speaker is not None:
            self.speaker.stop()
            self.speaker.deleteLater()
            self.speaker=None
        self.status.setText(message)
        self.start_button.setEnabled(True)
        self.stop_button.setEnabled(False)
        self.model.setEnabled(True)
        self.consent.setEnabled(True)
        self.spoken.setEnabled(True)

    def done(self,result):
        self.cancel.set()
        self.timer.stop()
        if self.speaker is not None:self.speaker.stop()
        super().done(result)
