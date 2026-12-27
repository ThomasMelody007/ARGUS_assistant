from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QWidget,QVBoxLayout,QCheckBox,QLabel,QPushButton
from .reminders import ReminderTracker
from .routines import Routines
from .routines_ui import RoutinesDialog
from .security import Credentials
from .storage import get_setting,set_setting

class RemindersPage(QWidget):
    def __init__(self,runtime,service,notify,routine_service=None,context_callback=None):
        super().__init__()
        self.runtime=runtime
        self.workspace_locked=False
        self.service=service
        self.notify=notify
        self.context_callback=context_callback
        self.tracker=ReminderTracker()
        self.future=None
        self.routine_service=routine_service or (lambda:Routines(runtime.config.root/"routines.db",Credentials()))
        self.routine_future=None
        self.routine_ticks=15
        layout=QVBoxLayout(self)
        self.enabled=QCheckBox("Notify me when local tasks or assignments are due while ARGUS is running")
        self.enabled.setChecked(get_setting(runtime.config.database,"task_reminders","false")=="true")
        self.enabled.toggled.connect(self.save)
        layout.addWidget(self.enabled)
        self.status=QLabel("Notifications contain only the number of newly due tasks and assignments, not their titles.")
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        self.routines_enabled=QCheckBox("Enable in-app alarms and recurring routine notifications")
        self.routines_enabled.setChecked(get_setting(runtime.config.database,"routine_reminders","false")=="true")
        self.routines_enabled.toggled.connect(self.save_routines)
        layout.addWidget(self.routines_enabled)
        manage=QPushButton("Manage alarms and routines")
        manage.clicked.connect(self.manage_routines)
        layout.addWidget(manage)
        self.routine_status=QLabel("One-time alarms are delivered when next running if missed. Recurring routines use local time and a 15-minute window. No notification when ARGUS is closed.")
        self.routine_status.setWordWrap(True)
        layout.addWidget(self.routine_status)
        layout.addStretch(1)
        self.timer=QTimer(self)
        self.timer.timeout.connect(self.check)
        self.timer.start(1000)
        self.ticks=0

    def save(self,enabled):
        set_setting(self.runtime.config.database,"task_reminders","true" if enabled else "false")

    def save_routines(self,enabled):
        set_setting(self.runtime.config.database,"routine_reminders","true" if enabled else "false")
        if enabled:self.routine_ticks=15

    def manage_routines(self):
        dialog=RoutinesDialog(self.routine_service,self,context_callback=self.context_callback)
        dialog.exec()
        dialog.deleteLater()

    def check_routines(self):
        if self.routine_future is not None and self.routine_future.done():
            try:
                count=self.routine_future.result()
                if count:
                    self.notify(f"{count} local alarm(s)/routine(s) due. Open Reminders to review.")
                    self.routine_status.setText(f"{count} local alarm(s)/routine(s) notified. Titles remain private.")
            except Exception:
                self.routine_status.setText("Routine notifications unavailable: secure storage could not be opened.")
            self.routine_future=None
            self.routines_enabled.setEnabled(True)
        self.routine_ticks+=1
        if self.routine_future is None and self.routines_enabled.isChecked() and self.routine_ticks>=15:
            self.routine_ticks=0
            self.routines_enabled.setEnabled(False)
            self.routine_future=self.runtime.tasks.submit(lambda:self.routine_service().claim_due())

    def set_workspace_locked(self,locked):
        self.workspace_locked=locked

    def check(self):
        if self.workspace_locked:return
        self.check_routines()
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
