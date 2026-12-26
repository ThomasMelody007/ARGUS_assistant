from datetime import datetime
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QWidget, QVBoxLayout, QLabel, QCheckBox, QPlainTextEdit, QPushButton
from .weekly_review import build_review, should_review, week_key
from .planner import Planner
from .habits import Habits
from .goals import Goals
from .security import Credentials
from .storage import get_setting, set_setting


class WeeklyReviewPage(QWidget):
    def __init__(self, runtime):
        super().__init__()
        self.runtime, self.future = runtime, None
        self.scheduled_key = None
        self.db = runtime.config.database
        layout = QVBoxLayout(self)
        self.status = QLabel("Review recorded local tasks, habits and goals. Reports are not stored automatically.")
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        self.output = QPlainTextEdit()
        self.output.setReadOnly(True)
        self.output.setAccessibleName("Weekly review")
        layout.addWidget(self.output, 1)
        self.generate = QPushButton("Generate weekly review")
        self.generate.clicked.connect(self.start)
        layout.addWidget(self.generate)
        self.enabled = QCheckBox("Automatically generate on Sunday after 18:00 while ARGUS is running")
        self.enabled.setChecked(get_setting(self.db, "weekly_review_enabled", "false") == "true")
        self.enabled.toggled.connect(lambda enabled: set_setting(self.db, "weekly_review_enabled", "true" if enabled else "false"))
        layout.addWidget(self.enabled)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.poll)
        self.timer.start(2000)

    def start(self, checked=False, scheduled=False):
        if self.future is not None:
            return
        now = datetime.now().astimezone()
        self.scheduled_key = week_key(now) if scheduled else None
        self.generate.setEnabled(False)
        self.status.setText("Preparing local review…")
        root = self.runtime.config.root
        def work():
            vault = Credentials()
            return build_review(Planner(root / "planner.db", vault), Habits(root / "habits.db", vault), Goals(root / "goals.db", vault), now)
        self.future = self.runtime.tasks.submit(work)

    def poll(self):
        if self.future is not None and self.future.done():
            try:
                self.output.setPlainText(self.future.result())
                if self.scheduled_key:
                    set_setting(self.db, "weekly_review_last", self.scheduled_key)
                self.status.setText("Weekly review ready · local recorded data only.")
            except Exception:
                self.status.setText("Review could not be generated.")
                if self.scheduled_key:
                    self.enabled.setChecked(False)
            self.future = None
            self.generate.setEnabled(True)
        if self.future is None and self.enabled.isChecked():
            now = datetime.now().astimezone()
            if should_review(now, get_setting(self.db, "weekly_review_last", "")):
                self.start(scheduled=True)
