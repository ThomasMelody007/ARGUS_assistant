from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QWidget,QVBoxLayout,QCheckBox,QLabel
from .reminders import ReminderTracker
from .storage import get_setting,set_setting

class RemindersPage(QWidget):
    def __init__(self,runtime,service,notify):
        super().__init__()
        self.runtime=runtime
        self.service=service
        self.notify=notify
        self.tracker=ReminderTracker()
        self.future=None
        layout=QVBoxLayout(self)
        self.enabled=QCheckBox("Notify me when local tasks or assignments are due while ARGUS is running")
        self.enabled.setChecked(get_setting(runtime.config.database,"task_reminders","false")=="true")
        self.enabled.toggled.connect(self.save)
        layout.addWidget(self.enabled)
        self.status=QLabel("Notifications contain only the number of newly due tasks and assignments, not their titles.")
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        self.timer=QTimer(self)
        self.timer.timeout.connect(self.check)
        self.timer.start(1000)
        self.ticks=0

    def save(self,enabled):
        set_setting(self.runtime.config.database,"task_reminders","true" if enabled else "false")

    def check(self):
        if self.future is not None and self.future.done():
            try:
                count=self.future.result()
                if self.enabled.isChecked() and count:
                    self.notify(f"{count} local task(s)/assignment(s) due. Open Tasks to review.")
                    self.status.setText(f"{count} new due task(s)/assignment(s) detected.")
            except Exception:
                self.status.setText("Task reminders unavailable: secure storage could not be opened.")
            self.future=None
        self.ticks+=1
        if self.future is None and self.enabled.isChecked() and self.ticks>=60:
            self.ticks=0
            self.future=self.runtime.tasks.submit(lambda:self.tracker.check(self.service()))
