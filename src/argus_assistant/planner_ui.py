from datetime import date, datetime, timezone, timedelta
from PySide6.QtCore import QDateTime, Qt, QTimer
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLabel, QListWidget, QListWidgetItem,
    QLineEdit, QPlainTextEdit, QDateTimeEdit, QCheckBox, QMessageBox, QComboBox, QFileDialog,
)
from .planner import Planner
from .security import Credentials
from .calendar_import import import_ics
from .personal_context import planner_context

class PlannerPage(QWidget):
    def __init__(self, runtime, kind, planner=None, context_callback=None):
        super().__init__()
        self.runtime = runtime
        self.kind = kind
        self.context_callback=context_callback
        self.planner = planner
        self.records = {}
        self.import_future=None
        layout = QVBoxLayout(self)
        self.status = QLabel("Load your encrypted local planner.")
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        refresh = QPushButton("Load / refresh")
        refresh.clicked.connect(self.refresh)
        layout.addWidget(refresh)
        if kind=="event":
            self.import_button=QPushButton("Import iCalendar events (.ics)")
            self.import_button.clicked.connect(self.import_calendar)
            layout.addWidget(self.import_button)
            self.import_timer=QTimer(self)
            self.import_timer.setInterval(250)
            self.import_timer.timeout.connect(self.poll_import)
        self.items = QListWidget()
        self.items.setAccessibleName("Planner entries")
        self.items.currentItemChanged.connect(self.select)
        layout.addWidget(self.items, 1)
        self.description = QLabel("")
        self.description.setTextFormat(Qt.TextFormat.PlainText)
        self.description.setWordWrap(True)
        layout.addWidget(self.description)
        self.title = QLineEdit()
        self.title.setPlaceholderText("New entry title")
        layout.addWidget(self.title)
        self.module = QLineEdit()
        self.module.setPlaceholderText("University module or course")
        self.module.setAccessibleName("University module")
        self.module.setMaxLength(120)
        if kind == "assignment":
            layout.addWidget(self.module)
        else:
            self.module.hide()
        self.notes = QPlainTextEdit()
        self.notes.setPlaceholderText("Notes")
        self.notes.setMaximumHeight(100)
        layout.addWidget(self.notes)
        self.has_date = QCheckBox("Set deadline")
        self.when = QDateTimeEdit(QDateTime.currentDateTime())
        self.when.setCalendarPopup(True)
        self.when.setDisplayFormat("ddd d MMM yyyy HH:mm")
        if kind=="event":
            self.all_day=QCheckBox("All-day event (one calendar date)")
            self.all_day.toggled.connect(lambda enabled:self.when.setDisplayFormat("ddd d MMM yyyy" if enabled else "ddd d MMM yyyy HH:mm"))
            layout.addWidget(self.all_day)
        if kind in ("event", "assignment"):
            self.has_date.setChecked(True)
            self.has_date.setVisible(False)
        else:
            self.has_date.toggled.connect(self.when.setEnabled)
            self.when.setEnabled(False)
        if kind == "note":
            self.when.setVisible(False)
            self.has_date.setVisible(False)
        else:
            layout.addWidget(self.has_date)
            layout.addWidget(self.when)
        buttons = QHBoxLayout()
        add = QPushButton("Add")
        add.clicked.connect(self.add)
        buttons.addWidget(add)
        if kind in ("task", "assignment"):
            done = QPushButton("Toggle complete")
            done.clicked.connect(self.toggle)
            buttons.addWidget(done)
        delete = QPushButton("Delete selected")
        delete.clicked.connect(self.remove)
        buttons.addWidget(delete)
        layout.addLayout(buttons)
        if context_callback is not None and kind in ("event","task","assignment"):
            self.prepare=QPushButton("Prepare selected saved entry in local AI")
            self.prepare.clicked.connect(self.handoff)
            layout.addWidget(self.prepare)

    def service(self):
        if self.planner is None:
            self.planner = Planner(self.runtime.config.root / "planner.db", Credentials())
        return self.planner

    def refresh(self):
        try:
            rows = self.service().list(self.kind)
        except Exception:
            self.status.setText("Could not open encrypted planner.")
            return
        self.records = {row["id"]:row for row in rows}
        self.items.clear()
        for row in rows:
            if row.get("all_day_start"):
                start=date.fromisoformat(row["all_day_start"])
                last=date.fromisoformat(row["all_day_end"])-timedelta(days=1)
                when=f"All day · {start.isoformat()}" + (f" – {last.isoformat()}" if last!=start else "")
            else:
                when = datetime.fromisoformat(row["when"]).astimezone().strftime("%d %b %Y · %H:%M") if row["when"] else ("" if self.kind == "note" else "No deadline")
            prefix = "Completed · " if row["done"] else ""
            module = row.get("module", "")
            item = QListWidgetItem(prefix + (module + " · " if module else "") + row["title"] + (" · " + when if when else ""))
            item.setData(Qt.ItemDataRole.UserRole, row["id"])
            self.items.addItem(item)
        self.status.setText(f"{len(rows)} entries")
        self.description.clear()

    def select(self, current, previous=None):
        if current:
            row = self.records.get(current.data(Qt.ItemDataRole.UserRole))
            self.description.setText(row["notes"] if row else "")

    def selected_id(self):
        item = self.items.currentItem()
        return item.data(Qt.ItemDataRole.UserRole) if item is not None else None

    def add(self):
        try:
            if self.kind=="event" and self.all_day.isChecked():
                selected=date.fromisoformat(self.when.date().toString(Qt.DateFormat.ISODate))
                self.service().add_all_day(self.title.text(),selected,notes=self.notes.toPlainText())
            else:
                when = datetime.fromtimestamp(self.when.dateTime().toSecsSinceEpoch(), timezone.utc) if self.has_date.isChecked() else None
                self.service().add(self.kind, self.title.text(), when, self.notes.toPlainText(), self.module.text())
            self.title.clear()
            self.module.clear()
            self.notes.clear()
            self.refresh()
        except ValueError:
            self.status.setText("Enter a valid title, date and module (for assignments).")
        except Exception:
            self.status.setText("Could not save entry securely.")

    def toggle(self):
        ident = self.selected_id()
        if ident:
            try:
                self.service().set_done(ident, not self.records[ident]["done"])
                self.refresh()
            except Exception:
                self.status.setText("Could not update task.")

    def remove(self):
        ident = self.selected_id()
        if ident and QMessageBox.question(self, "Delete entry", "Delete the selected entry?") == QMessageBox.StandardButton.Yes:
            try:
                self.service().remove(ident)
                self.refresh()
            except Exception:
                self.status.setText("Could not delete entry.")


    def import_calendar(self):
        if self.import_future is not None:
            return
        path,_=QFileDialog.getOpenFileName(self,"Choose a local calendar export","","iCalendar (*.ics)")
        if not path:
            return
        if QMessageBox.question(self,"Import calendar","Import timezone-aware timed and non-recurring all-day events? Supported timed daily/weekly and date-based monthly/yearly recurrence is expanded for the next 90 days. Cancelled, recurring all-day, floating-time and unsupported series are skipped.")!=QMessageBox.StandardButton.Yes:
            return
        try:
            self.import_button.setEnabled(False)
            self.import_future=self.runtime.tasks.submit(import_ics,self.service(),path)
            self.import_timer.start()
            self.status.setText("Importing calendar locally…")
        except Exception:
            self.import_button.setEnabled(True)
            self.status.setText("Secure calendar storage unavailable.")

    def poll_import(self):
        if self.import_future is None or not self.import_future.done():
            return
        try:
            added,duplicates,skipped=self.import_future.result()
            self.refresh()
            self.status.setText(f"{added} imported · {duplicates} duplicates · {skipped} unsupported/invalid events skipped.")
        except Exception:
            self.status.setText("Calendar import failed. Existing records were preserved.")
        self.import_future=None
        self.import_timer.stop()
        self.import_button.setEnabled(True)

    def handoff(self):
        row=self.records.get(self.selected_id())
        if row is None or self.context_callback is None:
            self.status.setText("Select a saved entry first.")
            return
        try:prompt=planner_context(row)
        except (KeyError,TypeError,ValueError):
            self.status.setText("Saved planner context unavailable.")
            return
        if QMessageBox.question(self,"Review planner context","Copy the last loaded saved title, date/time, recorded completion state and module where applicable into an editable local AI draft? Notes are omitted. Nothing is sent automatically.",QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No,QMessageBox.StandardButton.No)!=QMessageBox.StandardButton.Yes:return
        if self.context_callback(prompt) is False:
            self.status.setText("Local chat could not accept a new draft. Existing drafts are preserved.")
