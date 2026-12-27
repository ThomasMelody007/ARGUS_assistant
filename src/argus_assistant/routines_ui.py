from datetime import datetime,timezone
from PySide6.QtCore import Qt,QDateTime,QTime
from PySide6.QtWidgets import (QDialog,QVBoxLayout,QHBoxLayout,QLabel,QLineEdit,QComboBox,
    QDateTimeEdit,QTimeEdit,QCheckBox,QPushButton,QListWidget,QListWidgetItem,QMessageBox)

from .personal_context import routine_context

DAYS=("Mon","Tue","Wed","Thu","Fri","Sat","Sun")

class RoutinesDialog(QDialog):
    def __init__(self,service,parent=None,context_callback=None):
        super().__init__(parent)
        self.service=service
        self.context_callback=context_callback
        self.records={}
        self.setWindowTitle("Local alarms and recurring routines")
        self.resize(620,490)
        layout=QVBoxLayout(self)
        self.status=QLabel("Schedules use local Windows time. Notifications only while ARGUS is running and reminders are enabled.")
        self.status.setWordWrap(True)
        self.status.setTextFormat(Qt.TextFormat.PlainText)
        layout.addWidget(self.status)
        self.title=QLineEdit()
        self.title.setPlaceholderText("Alarm or routine name")
        self.title.setMaxLength(200)
        layout.addWidget(self.title)
        self.mode=QComboBox()
        self.mode.addItems(["One-time alarm","Repeat on selected weekdays"])
        layout.addWidget(self.mode)
        self.when=QDateTimeEdit(QDateTime.currentDateTime().addSecs(300))
        self.when.setCalendarPopup(True)
        self.when.setDisplayFormat("dd MMM yyyy HH:mm")
        layout.addWidget(self.when)
        self.time=QTimeEdit(QTime(9,0))
        self.time.setDisplayFormat("HH:mm")
        layout.addWidget(self.time)
        days=QHBoxLayout()
        self.weekdays=[]
        for name in DAYS:
            box=QCheckBox(name)
            box.setChecked(True)
            self.weekdays.append(box)
            days.addWidget(box)
        layout.addLayout(days)
        self.add=QPushButton("Save local schedule")
        self.add.clicked.connect(self.save)
        layout.addWidget(self.add)
        self.rows=QListWidget()
        self.rows.setAccessibleName("Saved alarm and routine schedules")
        layout.addWidget(self.rows,1)
        actions=QHBoxLayout()
        self.refresh=QPushButton("Refresh")
        self.refresh.clicked.connect(self.reload)
        actions.addWidget(self.refresh)
        self.remove=QPushButton("Remove selected")
        self.remove.clicked.connect(self.delete)
        actions.addWidget(self.remove)
        close=QPushButton("Close")
        close.clicked.connect(self.reject)
        actions.addWidget(close)
        layout.addLayout(actions)
        if context_callback is not None:
            self.prepare=QPushButton("Prepare selected saved schedule in local AI")
            self.prepare.clicked.connect(self.handoff)
            layout.addWidget(self.prepare)
        self.mode.currentIndexChanged.connect(self.change_mode)
        self.change_mode()
        self.reload()

    def change_mode(self,*_):
        weekly=self.mode.currentIndex()==1
        self.when.setVisible(not weekly)
        self.time.setVisible(weekly)
        for box in self.weekdays:
            box.setVisible(weekly)

    def save(self):
        try:
            service=self.service()
            if self.mode.currentIndex()==0:
                # Qt uses the Windows local clock; convert explicitly to an instant.
                value=datetime.fromtimestamp(self.when.dateTime().toMSecsSinceEpoch()/1000,timezone.utc)
                if value<=datetime.now(timezone.utc):
                    raise ValueError("Select a future time.")
                service.add_once(self.title.text(),value)
            else:
                value=self.time.time()
                service.add_weekly(self.title.text(),value.hour(),value.minute(),[i for i,box in enumerate(self.weekdays) if box.isChecked()])
            self.title.clear()
            self.reload()
            self.status.setText("Schedule saved. Enable alarms in Reminders to receive notifications.")
        except ValueError as exc:
            self.status.setText(str(exc))
        except Exception:
            self.status.setText("Could not save schedule. Secure local storage is unavailable.")

    def reload(self):
        try:
            rows=self.service().list()
            self.records={row["id"]:row for row in rows}
            self.rows.clear()
            for row in rows:
                if row["kind"]=="once":
                    when=datetime.fromisoformat(row["when"]).astimezone().strftime("%d %b %Y %H:%M")
                    detail=when+(" · notified" if row["last_fired"] else " · pending")
                else:
                    detail=", ".join(DAYS[i] for i in row["weekdays"])+f" at {row['hour']:02d}:{row['minute']:02d}"
                    if row["last_fired"]:
                        detail+=f" · last notified {row['last_fired']}"
                item=QListWidgetItem(f"{row['title']} — {detail}")
                item.setData(Qt.ItemDataRole.UserRole,row["id"])
                self.rows.addItem(item)
        except Exception:
            self.records.clear()
            self.rows.clear()
            self.status.setText("Could not read encrypted schedules.")

    def delete(self):
        item=self.rows.currentItem()
        if item is None:return
        if QMessageBox.question(self,"Remove schedule","Remove the selected local alarm or routine?",QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No,QMessageBox.StandardButton.No)!=QMessageBox.StandardButton.Yes:
            return
        try:
            self.service().remove(item.data(Qt.ItemDataRole.UserRole))
            self.reload()
            self.status.setText("Schedule removed.")
        except Exception:
            self.status.setText("Could not remove schedule.")

    def handoff(self):
        item=self.rows.currentItem()
        row=self.records.get(item.data(Qt.ItemDataRole.UserRole)) if item else None
        if row is None or self.context_callback is None:
            self.status.setText("Select a saved schedule first.")
            return
        try:prompt=routine_context(row)
        except (KeyError,TypeError,ValueError):
            self.status.setText("Saved schedule context unavailable.")
            return
        if QMessageBox.question(self,"Review schedule context","Copy the saved title and scheduled time or weekdays into an editable local AI draft? No notification history is copied. Nothing is sent automatically.",
                                QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No,QMessageBox.StandardButton.No)!=QMessageBox.StandardButton.Yes:return
        if self.context_callback(prompt) is False:
            self.status.setText("Local chat could not accept a new draft. Existing drafts are preserved.")
        else:self.accept()
