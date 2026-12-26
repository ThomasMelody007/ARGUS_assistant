from threading import Event
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPlainTextEdit, QPushButton,
    QFileDialog, QSlider, QComboBox,
)
from PySide6.QtCore import Qt
from .voice import record_and_transcribe, transcribe_wav

class VoicePage(QWidget):
    def __init__(self, runtime, send_to_chat):
        super().__init__()
        self.runtime = runtime
        self.send_to_chat = send_to_chat
        self.speaker = None
        self.model_dir = None
        self.future = None
        self.cancel = Event()
        layout = QVBoxLayout(self)
        self.status = QLabel("Microphone off. Select a local speech model to enable recognition.")
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        self.model_label = QLabel("No speech model selected")
        self.model_label.setWordWrap(True)
        layout.addWidget(self.model_label)
        select = QPushButton("Select local Vosk model")
        select.clicked.connect(self.choose_model)
        layout.addWidget(select)
        controls = QHBoxLayout()
        self.record = QPushButton("Record (max 15 seconds)")
        self.record.clicked.connect(self.start_recording)
        controls.addWidget(self.record)
        self.stop = QPushButton("Stop recording")
        self.stop.clicked.connect(self.cancel.set)
        controls.addWidget(self.stop)
        self.file = QPushButton("Transcribe WAV")
        self.file.clicked.connect(self.transcribe_file)
        controls.addWidget(self.file)
        layout.addLayout(controls)
        self.text = QPlainTextEdit()
        self.text.setPlaceholderText("Transcript or text to speak")
        layout.addWidget(self.text)
        send = QPushButton("Use text in AI Chat")
        send.clicked.connect(lambda: self.send_to_chat(self.text.toPlainText()))
        layout.addWidget(send)
        enable = QPushButton("Enable Windows speech output")
        enable.clicked.connect(self.enable_speech)
        layout.addWidget(enable)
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
        ready = self.model_dir is not None and self.future is None
        self.record.setEnabled(ready)
        self.file.setEnabled(ready)
        self.stop.setEnabled(self.future is not None)

    def choose_model(self):
        directory = QFileDialog.getExistingDirectory(self, "Select extracted Vosk model")
        if directory:
            self.model_dir = directory
            self.model_label.setText(directory)
            self.buttons()

    def start_recording(self):
        if self.future is not None or self.model_dir is None:
            return
        self.cancel = Event()
        self.status.setText("Microphone requested — recording may begin after model loading. Stop at any time.")
        self.future = self.runtime.tasks.submit(record_and_transcribe, self.model_dir, self.cancel)
        self.buttons()

    def transcribe_file(self):
        if self.future is not None or self.model_dir is None:
            return
        path, _ = QFileDialog.getOpenFileName(self, "Select offline audio", "", "WAV (*.wav)")
        if path:
            self.cancel = Event()
            self.status.setText("Transcribing selected audio locally")
            self.future = self.runtime.tasks.submit(transcribe_wav, path, self.model_dir, self.cancel)
            self.buttons()

    def poll(self):
        if self.future is not None and self.future.done():
            try:
                result = self.future.result()
                self.text.setPlainText(result)
                self.status.setText("Microphone off · transcript ready" if result else "Microphone off · no speech recognised")
            except Exception:
                self.status.setText("Microphone off · recognition unavailable. Check voice dependencies, model and input device.")
            self.future = None
            self.buttons()

    def enable_speech(self):
        if self.speaker is not None:
            return
        try:
            from PySide6.QtTextToSpeech import QTextToSpeech
            if "sapi" not in QTextToSpeech.availableEngines():
                self.status.setText("Windows SAPI speech engine unavailable.")
                return
            self.speaker = QTextToSpeech("sapi", self)
            self.voice_list = self.speaker.availableVoices()
            self.voices.addItems([voice.name() for voice in self.voice_list])
            self.speak.setEnabled(bool(self.voice_list))
            self.status.setText("Windows speech output enabled" if self.voice_list else "No installed SAPI voices found")
        except Exception:
            self.status.setText("Windows speech output unavailable.")

    def set_voice(self, index):
        if self.speaker is not None and 0 <= index < len(self.voice_list):
            self.speaker.setVoice(self.voice_list[index])

    def say(self):
        if self.speaker is not None:
            self.speaker.setRate(self.rate.value()/10)
            self.speaker.setVolume(self.volume.value()/100)
            self.speaker.say(self.text.toPlainText()[:10000])

    def stop_speech(self):
        if self.speaker is not None:
            self.speaker.stop()
