from datetime import date
from PySide6.QtCore import QDate, Qt
from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
    QPlainTextEdit, QSpinBox, QCheckBox, QDateEdit, QListWidget, QListWidgetItem,
    QPushButton, QMessageBox)
from .goals import Goals
from .security import Credentials
from .personal_context import goal_context


class GoalsPage(QWidget):
    def __init__(self, runtime, service=None, context_callback=None):
        super().__init__()
        self.runtime, self.goals = runtime, service
        self.context_callback=context_callback
        self.records, self.ident = {}, None
        layout = QVBoxLayout(self)
        self.status = QLabel("Personal goals · manually track your progress.")
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        self.rows = QListWidget()
        self.rows.setAccessibleName("Personal goals")
        self.rows.currentItemChanged.connect(self.select)
        layout.addWidget(self.rows, 1)
        self.title = QLineEdit()
        self.title.setPlaceholderText("Goal name")
        self.title.setMaxLength(200)
        layout.addWidget(self.title)
        self.notes = QPlainTextEdit()
        self.notes.setPlaceholderText("Plan and notes")
        self.notes.setMaximumHeight(100)
        layout.addWidget(self.notes)
        self.progress = QSpinBox()
        self.progress.setRange(0, 100)
        self.progress.setSuffix("%")
        self.progress.setAccessibleName("Goal progress")
        layout.addWidget(QLabel("Progress"))
        layout.addWidget(self.progress)
        self.has_target = QCheckBox("Set target date")
        self.target = QDateEdit(QDate.currentDate())
        self.target.setCalendarPopup(True)
        self.target.setEnabled(False)
        self.has_target.toggled.connect(self.target.setEnabled)
        layout.addWidget(self.has_target)
        layout.addWidget(self.target)
        buttons = QHBoxLayout()
        for label, fn in (("Load / refresh", self.refresh), ("New goal", self.clear_form), ("Save goal", self.save), ("Delete selected", self.remove)):
            button = QPushButton(label)
            button.clicked.connect(fn)
            buttons.addWidget(button)
        layout.addLayout(buttons)
        if context_callback is not None:
            self.prepare=QPushButton("Prepare selected saved goal in local AI")
            self.prepare.clicked.connect(self.handoff)
            layout.addWidget(self.prepare)

    def service(self):
        if self.goals is None:
            self.goals = Goals(self.runtime.config.root / "goals.db", Credentials())
        return self.goals

    def refresh(self):
        try:
            rows = self.service().list()
        except Exception:
            self.status.setText("Encrypted goals unavailable.")
            return
        self.clear_form()
        self.records = {row["id"]: row for row in rows}
        self.rows.clear()
        for row in rows:
            item = QListWidgetItem(f"{row['title']} · {row['progress']}% · {row['status']}" + (f" · {row['target']}" if row['target'] else ""))
            item.setData(Qt.ItemDataRole.UserRole, row["id"])
            self.rows.addItem(item)
        self.status.setText(f"{len(rows)} local goal(s).")

    def clear_form(self):
        self.ident = None
        self.rows.setCurrentRow(-1)
        self.title.clear()
        self.notes.clear()
        self.progress.setValue(0)
        self.has_target.setChecked(False)
        self.target.setDate(QDate.currentDate())

    def select(self, current, previous=None):
        if current is None:
            return
        row = self.records.get(current.data(Qt.ItemDataRole.UserRole))
        if row:
            self.ident = row["id"]
            self.title.setText(row["title"])
            self.notes.setPlainText(row["notes"])
            self.progress.setValue(row["progress"])
            self.has_target.setChecked(row["target"] is not None)
            if row["target"]:
                self.target.setDate(QDate.fromString(row["target"], Qt.DateFormat.ISODate))

    def save(self):
        try:
            target = date.fromisoformat(self.target.date().toString(Qt.DateFormat.ISODate)) if self.has_target.isChecked() else None
            self.service().save(self.title.text(), target, self.notes.toPlainText(), self.progress.value(), self.ident)
            self.refresh()
            self.status.setText("Goal saved locally.")
        except ValueError:
            self.status.setText("Enter a valid goal name and notes of up to 4,000 characters.")
        except Exception:
            self.status.setText("Could not save encrypted goal.")

    def remove(self):
        if self.ident and QMessageBox.question(self, "Delete goal", "Delete the selected personal goal?") == QMessageBox.StandardButton.Yes:
            try:
                self.service().remove(self.ident)
                self.refresh()
            except Exception:
                self.status.setText("Could not delete goal.")

    def handoff(self):
        item=self.rows.currentItem()
        row=self.records.get(item.data(Qt.ItemDataRole.UserRole)) if item else None
        if row is None or self.context_callback is None:
            self.status.setText("Select a saved goal first.")
            return
        try:prompt=goal_context(row)
        except (KeyError,TypeError,ValueError):
            self.status.setText("Saved goal context unavailable.")
            return
        if QMessageBox.question(self,"Review goal context","Copy the last loaded saved goal title, target date and recorded progress into an editable local AI draft? Notes and unsaved changes are omitted. Nothing is sent automatically.",QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No,QMessageBox.StandardButton.No)!=QMessageBox.StandardButton.Yes:return
        if self.context_callback(prompt) is False:
            self.status.setText("Local chat could not accept a new draft. Existing drafts are preserved.")
