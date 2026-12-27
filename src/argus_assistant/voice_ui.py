from threading import Event
from queue import SimpleQueue,Empty
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPlainTextEdit, QPushButton,
    QFileDialog, QSlider, QComboBox, QLineEdit, QMessageBox, QProgressBar,
)
from PySide6.QtCore import Qt
from .voice_visual import VoiceCore
from .voice import record_and_transcribe, transcribe_wav, input_devices, wake_words, listen_for_wake, utility_command

class VoicePage(QWidget):
    def __init__(self, runtime, send_to_chat, ask_local=None, latest_answer=None, utility_callback=None):
        super().__init__()
        self.runtime = runtime
        self.send_to_chat = send_to_chat
        self.ask_local=ask_local
        self.latest_answer=latest_answer
        self.utility_callback=utility_callback
        self.speaker = None
        self.speaking = False
        self.session_dialog=None
        self.vision_dialog=None
        self.workspace_locked=False
        self.microphone_blocked=False
        self.camera_blocked=False
        self.ptt_active=False
        self.wake_active=False
        self.discard_result=False
        self.model_dir = None
        self.future = None
        self.discovery = None
        self.input_rows=[]
        self.states=SimpleQueue()
        self.cancel = Event()
        layout = QVBoxLayout(self)
        self.status = QLabel("Microphone off. Select a local speech model to enable recognition.")
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        self.core=VoiceCore()
        layout.addWidget(self.core)
        self.activity=QProgressBar()
        self.activity.setTextVisible(False)
        self.activity.setRange(0,1)
        self.activity.setValue(0)
        self.activity.setAccessibleName("Recognition or speech activity, not microphone level")
        self.activity.setMaximumHeight(5)
        layout.addWidget(self.activity)
        self.model_label = QLabel("No speech model selected")
        self.model_label.setWordWrap(True)
        layout.addWidget(self.model_label)
        select = QPushButton("Select local Vosk model")
        select.clicked.connect(self.choose_model)
        layout.addWidget(select)
        self.detect=QPushButton("Detect microphone devices")
        self.detect.clicked.connect(self.discover)
        layout.addWidget(self.detect)
        self.microphone=QComboBox()
        self.microphone.setAccessibleName("Input microphone")
        self.microphone.addItem("System default (not yet checked)")
        layout.addWidget(self.microphone)
        self.microphone.currentIndexChanged.connect(lambda *_:self.buttons())
        controls = QHBoxLayout()
        self.record = QPushButton("Record (max 15 seconds)")
        self.record.clicked.connect(self.start_recording)
        controls.addWidget(self.record)
        self.ptt=QPushButton("Hold to talk")
        self.ptt.setAutoRepeat(False)
        self.ptt.pressed.connect(self.start_push_to_talk)
        self.ptt.released.connect(self.release_push_to_talk)
        controls.addWidget(self.ptt)
        self.stop = QPushButton("Stop recording")
        self.stop.clicked.connect(self.stop_recording)
        controls.addWidget(self.stop)
        self.file = QPushButton("Transcribe WAV")
        self.file.clicked.connect(self.transcribe_file)
        controls.addWidget(self.file)
        layout.addLayout(controls)
        wake_row=QHBoxLayout()
        self.wake_phrase=QLineEdit("Hey ARGUS")
        self.wake_phrase.setAccessibleName("Local wake phrase")
        self.wake_phrase.setMaxLength(80)
        self.wake_button=QPushButton("Listen for wake phrase")
        self.wake_button.clicked.connect(self.start_wake)
        wake_row.addWidget(self.wake_phrase)
        wake_row.addWidget(self.wake_button)
        layout.addLayout(wake_row)
        self.session_button=QPushButton("Start bounded local voice conversation")
        self.session_button.clicked.connect(self.open_session)
        layout.addWidget(self.session_button)
        self.camera_button=QPushButton("Local camera / image intelligence")
        self.camera_button.clicked.connect(self.open_camera)
        layout.addWidget(self.camera_button)
        self.text = QPlainTextEdit()
        self.text.setPlaceholderText("Transcript or text to speak")
        layout.addWidget(self.text)
        send = QPushButton("Use text in AI Chat")
        send.clicked.connect(lambda: self.send_to_chat(self.text.toPlainText()))
        layout.addWidget(send)
        if utility_callback is not None:
            command=QPushButton("Review recognised Windows command")
            command.clicked.connect(self.review_command)
            layout.addWidget(command)
        if ask_local is not None:
            ask=QPushButton("Ask local AI with this text")
            ask.clicked.connect(self.ask_current)
            layout.addWidget(ask)
        if latest_answer is not None:
            load=QPushButton("Load latest local AI answer for speech")
            load.clicked.connect(self.load_answer)
            layout.addWidget(load)
        enable = QPushButton("Enable Windows speech output")
        enable.clicked.connect(self.enable_speech)
        layout.addWidget(enable)
        self.speech_status=QLabel("Speech output off")
        self.speech_status.setWordWrap(True)
        layout.addWidget(self.speech_status)
        self.voices = QComboBox()
        self.voices.setAccessibleName("Voice")
        self.voices.currentIndexChanged.connect(self.set_voice)
        layout.addWidget(self.voices)
        self.rate = QSlider(Qt.Orientation.Horizontal)
        self.rate.setRange(-10, 10)
        self.rate.setValue(0)
        self.volume = QSlider(Qt.Orientation.Horizontal)
        self.volume.setRange(0, 100)
        self.volume.setValue(70)
        for title, slider in [("Speaking rate", self.rate), ("Volume", self.volume)]:
            layout.addWidget(QLabel(title))
            layout.addWidget(slider)
        self.speak = QPushButton("Speak")
        self.speak.clicked.connect(self.say)
        self.speak.setEnabled(False)
        silence = QPushButton("Stop speaking")
        silence.clicked.connect(self.stop_speech)
        layout.addWidget(self.speak)
        layout.addWidget(silence)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.poll)
        self.timer.start(100)
        self.buttons()

    def buttons(self):
        ready = not self.workspace_locked and self.model_dir is not None and self.future is None and self.discovery is None
        index=self.microphone.currentIndex()
        supported=self.microphone_allowed() and (not self.input_rows or (0<=index<len(self.input_rows) and self.input_rows[index]["supported"]))
        self.record.setEnabled(ready and supported)
        self.wake_button.setEnabled(ready and supported)
        self.session_button.setEnabled(ready and supported)
        self.camera_button.setEnabled(not self.workspace_locked and self.future is None and self.session_dialog is None)
        self.wake_phrase.setEnabled(ready and supported)
        self.ptt.setEnabled(not self.workspace_locked and (self.ptt_active or (ready and supported)))
        self.file.setEnabled(ready)
        self.stop.setEnabled(self.future is not None)
        self.detect.setEnabled(not self.workspace_locked and self.future is None and self.discovery is None)
        self.microphone.setEnabled(not self.workspace_locked and self.future is None and self.discovery is None)
        self.update_activity()

    def microphone_allowed(self):
        if self.microphone_blocked:return False
        try:return self.runtime.config.microphone_allowed()
        except Exception:return False

    def revoke_microphone(self):
        self.microphone_blocked=True
        if self.session_dialog is not None:self.session_dialog.reject()
        self.discard_result=True
        self.stop_recording()
        self.status.setText("Microphone permission disabled; new capture blocked.")
        self.buttons()

    def update_activity(self):
        active=not self.workspace_locked and (self.future is not None or getattr(self,"speaking",False))
        self.activity.setRange(0,0 if active else 1)
        if not active:self.activity.setValue(0)
        if self.workspace_locked:phase="locked"
        elif self.future is not None:phase="stopping" if self.cancel.is_set() else "recognition"
        elif getattr(self,"speaking",False):phase="speaking"
        else:phase="idle"
        self.core.set_phase(phase)

    def review_command(self):
        if self.workspace_locked or self.future is not None or self.utility_callback is None:return
        name=utility_command(self.text.toPlainText())
        if name is None:
            self.status.setText("Try: Open Notepad, Open Calculator, or Open Task Manager. No arbitrary commands are supported.")
            return
        self.status.setText(self.utility_callback(name))

    def choose_model(self):
        directory = QFileDialog.getExistingDirectory(self, "Select extracted Vosk model")
        if directory:
            self.model_dir = directory
            self.model_label.setText(directory)
            self.buttons()

    def discover(self):
        if self.workspace_locked or self.discovery is not None or self.future is not None:
            return
        self.status.setText("Detecting microphones without opening an audio stream…")
        self.discovery=self.runtime.tasks.submit(input_devices)
        self.buttons()

    def start_push_to_talk(self):
        if not self.record.isEnabled() or not self.microphone_allowed():
            return
        self.ptt_active=True
        self.start_recording()

    def release_push_to_talk(self):
        if self.ptt_active:
            self.stop_recording()

    def stop_recording(self):
        self.ptt_active=False
        if self.wake_active:self.discard_result=True
        self.cancel.set()
        if self.future is not None:
            self.status.setText("Stopping local recognition…")
        self.buttons()

    def open_camera(self):
        if self.workspace_locked or self.future is not None or self.vision_dialog is not None:return
        from .local_vision_ui import LocalVisionDialog
        self.stop_speech()
        dialog=LocalVisionDialog(self.runtime,self,camera_enabled=True,camera_allowed=lambda:not self.workspace_locked and not self.camera_blocked and self.runtime.config.camera_allowed())
        self.vision_dialog=dialog
        try:dialog.exec()
        finally:
            self.vision_dialog=None
            dialog.deleteLater()

    def stop_camera(self):
        if self.vision_dialog is not None:self.vision_dialog.reject()

    def camera_active(self):
        return bool(self.vision_dialog is not None and self.vision_dialog.camera_dialog is not None and self.vision_dialog.camera_dialog.active)

    def open_session(self):
        if not self.session_button.isEnabled() or not self.microphone_allowed():return
        from .voice_session_ui import VoiceSessionDialog
        phrase=self.wake_phrase.text().strip()
        try:wake_words(phrase)
        except ValueError:
            self.status.setText("Choose two to five English wake words.");return
        self.stop_speech()
        index=self.microphone.currentIndex()
        device=self.input_rows[index]["index"] if self.input_rows and 0<=index<len(self.input_rows) else None
        dialog=VoiceSessionDialog(self.runtime,self.model_dir,phrase,device,self)
        self.session_dialog=dialog
        try:dialog.exec()
        finally:
            self.session_dialog=None
            dialog.deleteLater()

    def start_wake(self):
        if not self.wake_button.isEnabled() or not self.microphone_allowed():return
        try:
            phrase=self.wake_phrase.text().strip()
            wake_words(phrase)
        except ValueError:
            self.status.setText("Choose two to five English words for your wake phrase.")
            return
        if QMessageBox.question(self,"Enable bounded local wake listening",
            "Listen through the selected microphone for up to 60 seconds? After the wake phrase, capture one question for review. Audio stays local; nothing is sent to AI automatically.",
            QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No,QMessageBox.StandardButton.No)!=QMessageBox.StandardButton.Yes:return
        self.cancel=Event()
        self.discard_result=False
        self.wake_active=True
        self.stop_speech()
        index=self.microphone.currentIndex()
        device=self.input_rows[index]["index"] if self.input_rows and 0<=index<len(self.input_rows) else None
        self.status.setText("Loading local wake recognizer…")
        self.future=self.runtime.tasks.submit(listen_for_wake,self.model_dir,phrase,self.cancel,device=device,notify=self.states.put)
        self.buttons()

    def start_recording(self):
        if not self.record.isEnabled() or not self.microphone_allowed():
            return
        self.stop_speech()
        self.cancel = Event()
        self.discard_result=False
        self.status.setText("Microphone requested — recording may begin after model loading. Stop at any time.")
        index=self.microphone.currentIndex()
        device=self.input_rows[index]["index"] if self.input_rows and 0<=index<len(self.input_rows) else None
        self.future = self.runtime.tasks.submit(record_and_transcribe, self.model_dir, self.cancel, device=device, notify=self.states.put)
        self.buttons()

    def transcribe_file(self):
        if self.workspace_locked or self.future is not None or self.model_dir is None:
            return
        path, _ = QFileDialog.getOpenFileName(self, "Select offline audio", "", "WAV (*.wav)")
        if path:
            self.cancel = Event()
            self.discard_result=False
            self.status.setText("Transcribing selected audio locally")
            self.future = self.runtime.tasks.submit(transcribe_wav, path, self.model_dir, self.cancel)
            self.buttons()

    def poll(self):
        if self.discovery is not None and self.discovery.done():
            self.microphone.blockSignals(True)
            self.microphone.clear()
            try:
                rows=self.discovery.result()
                self.input_rows=[{"index":None,"name":"System default","default":True,"supported":any(r["default"] and r["supported"] for r in rows)}]+rows
                for row in self.input_rows:
                    self.microphone.addItem(row["name"] + (" · 16 kHz mono unavailable" if not row["supported"] else ""))
                self.status.setText(f"{len(rows)} input device(s) detected; microphone off.")
            except Exception:
                self.input_rows=[]
                self.microphone.addItem("System default (not checked)")
                self.status.setText("Microphone detection unavailable. Install optional voice dependencies.")
            finally:
                self.microphone.blockSignals(False)
                self.discovery=None
                self.buttons()
        while True:
            try:
                state=self.states.get_nowait()
                if self.future is not None and not self.cancel.is_set():
                    self.status.setText(state)
            except Empty:
                break
        if self.future is not None and self.future.done():
            try:
                result = self.future.result()
                if self.workspace_locked or self.discard_result:
                    self.status.setText("Microphone off · result discarded")
                elif self.wake_active and not result:
                    self.status.setText("Microphone off · no wake question detected")
                else:
                    self.text.setPlainText(result)
                    self.status.setText("Microphone off · transcript ready" if result else "Microphone off · no speech recognised")
            except Exception:
                self.status.setText("Microphone off · recognition unavailable. Check voice dependencies, model and input device.")
            self.future = None
            self.ptt_active=False
            self.wake_active=False
            self.buttons()

    def ask_current(self):
        if self.workspace_locked or self.ask_local is None:
            return
        text=self.text.toPlainText().strip()
        if not text:
            self.status.setText("Enter or transcribe a question first.")
            return
        self.status.setText(self.ask_local(text))

    def load_answer(self):
        if self.workspace_locked or self.latest_answer is None:
            return
        text=self.latest_answer()
        if text:
            self.text.setPlainText(text)
            self.status.setText("Local AI answer loaded. Review it, then click Speak to hear it.")
        else:
            self.status.setText("No completed local AI response available.")

    def enable_speech(self):
        if self.workspace_locked or self.speaker is not None:
            return
        try:
            from PySide6.QtTextToSpeech import QTextToSpeech
            if "sapi" not in QTextToSpeech.availableEngines():
                self.status.setText("Windows SAPI speech engine unavailable.")
                return
            self.speaker = QTextToSpeech("sapi", self)
            self.speaker.stateChanged.connect(self.speech_state)
            self.voice_list = self.speaker.availableVoices()
            self.voices.addItems([voice.name() for voice in self.voice_list])
            self.speak.setEnabled(bool(self.voice_list))
            self.speech_status.setText("Windows speech output ready" if self.voice_list else "No installed SAPI voices found")
        except Exception:
            self.status.setText("Windows speech output unavailable.")

    def set_voice(self, index):
        if self.speaker is not None and 0 <= index < len(self.voice_list):
            self.speaker.setVoice(self.voice_list[index])

    def speech_state(self,state):
        name=getattr(state,"name","")
        messages={"Speaking":"Speaking locally","Ready":"Speech ready · output idle",
                  "Paused":"Speech paused","Error":"Speech engine error","Synthesizing":"Preparing speech"}
        self.speaking=name in ("Speaking","Synthesizing","Paused")
        self.speech_status.setText(messages.get(name,"Speech engine state changed"))
        self.update_activity()

    def set_workspace_locked(self,locked):
        self.workspace_locked=locked
        if locked:
            self.stop_camera()
            if self.session_dialog is not None:self.session_dialog.reject()
            self.discard_result=True
            self.stop_recording()
            self.stop_speech()
            self.speech_status.setText("Speech stopped for privacy lock")
        self.speak.setEnabled(not locked and self.speaker is not None and bool(getattr(self,"voice_list",[])))
        self.buttons()

    def say(self):
        result=self.speak_text(self.text.toPlainText()[:10000])
        self.speech_status.setText(result)

    def speak_text(self,text):
        """Submit only one reviewed speech item, never over active recognition."""
        if (self.workspace_locked or self.future is not None or self.session_dialog is not None
                or self.vision_dialog is not None or self.speaking):
            return "Voice output busy or workspace locked."
        if self.speaker is None or not getattr(self,"voice_list",[]):
            return "Local Windows speech unavailable."
        if not isinstance(text,str) or not text.strip() or len(text)>10000:
            return "Select non-empty text up to 10,000 characters."
        try:
            self.speaker.setRate(self.rate.value()/10)
            self.speaker.setVolume(self.volume.value()/100)
            self.speaking=True
            self.update_activity()
            self.speaker.say(text)
            return "Text submitted to local Windows speech. Stop speech at any time."
        except Exception:
            self.speaking=False
            self.update_activity()
            return "Local speech output unavailable."

    def stop_speech(self):
        if self.speaker is not None:
            self.speaker.stop()
        self.speaking=False
        self.update_activity()
