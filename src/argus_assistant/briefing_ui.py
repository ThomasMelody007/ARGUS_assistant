from datetime import datetime
from PySide6.QtCore import QTimer, QTime
from PySide6.QtWidgets import QWidget, QVBoxLayout, QLabel, QPushButton, QPlainTextEdit, QCheckBox, QTimeEdit
from .briefing import build_briefing, should_run
from .planner import Planner
from .security import Credentials
from .storage import get_setting, set_setting

class BriefingPage(QWidget):
    def __init__(self, runtime, speak_callback):
        super().__init__()
        self.runtime = runtime
        self.speak_callback = speak_callback
        self.future = None
        self.scheduled = False
        self.path = runtime.config.database
        layout = QVBoxLayout(self)
        self.info = QLabel("Generate a briefing from your local planner and system. External services are not connected yet.")
        self.info.setWordWrap(True)
        layout.addWidget(self.info)
        self.output = QPlainTextEdit()
        self.output.setReadOnly(True)
        layout.addWidget(self.output, 1)
        self.generate = QPushButton("Generate briefing")
        self.generate.clicked.connect(self.start)
        layout.addWidget(self.generate)
        self.speak = QPushButton("Open in voice assistant")
        self.speak.clicked.connect(lambda: self.speak_callback(self.output.toPlainText()))
        self.speak.setEnabled(False)
        layout.addWidget(self.speak)
        self.schedule = QCheckBox("Generate daily while ARGUS is running")
        self.schedule.setChecked(get_setting(self.path, "briefing_enabled", "false") == "true")
        layout.addWidget(self.schedule)
        self.time = QTimeEdit()
        self.time.setDisplayFormat("HH:mm")
        saved = QTime.fromString(get_setting(self.path, "briefing_time", "07:30"), "HH:mm")
        self.time.setTime(saved if saved.isValid() else QTime(7,30))
        layout.addWidget(self.time)
        self.schedule.toggled.connect(self.save_preferences)
        self.time.timeChanged.connect(self.save_preferences)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.poll)
        self.timer.start(1000)

    def save_preferences(self, *_):
        set_setting(self.path, "briefing_enabled", "true" if self.schedule.isChecked() else "false")
        set_setting(self.path, "briefing_time", self.time.time().toString("HH:mm"))

    def start(self, checked=False, scheduled=False):
        if self.future is not None:
            return
        self.scheduled = scheduled
        self.generate.setEnabled(False)
        self.info.setText("Collecting local information…")
        def work():
            try:
                planner = Planner(self.runtime.config.root / "planner.db", Credentials())
            except Exception:
                planner = None
            return build_briefing(planner)
        self.future = self.runtime.tasks.submit(work)

    def poll(self):
        if self.future is not None and self.future.done():
            try:
                self.output.setPlainText(self.future.result())
                self.speak.setEnabled(True)
                if self.scheduled:
                    set_setting(self.path, "briefing_last_date", datetime.now().date().isoformat())
                self.info.setText("Briefing ready · local data only")
            except Exception:
                self.info.setText("Briefing generation failed.")
                if self.scheduled:
                    self.schedule.setChecked(False)
            self.future = None
            self.generate.setEnabled(True)
        if self.future is None and self.schedule.isChecked():
            now = datetime.now()
            time = self.time.time()
            if should_run(now, time.hour(), time.minute(), get_setting(self.path, "briefing_last_date", "")):
                self.start(scheduled=True)
