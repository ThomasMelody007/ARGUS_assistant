from datetime import datetime
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QLabel, QListWidget, QListWidgetItem, QPlainTextEdit, QPushButton, QMessageBox
from .briefing_history import BriefingHistory
from .security import Credentials


class BriefingHistoryPage(QWidget):
    def __init__(self, runtime, brief, service=None, kind="briefing"):
        if kind not in ("briefing", "research"):
            raise ValueError("Unsupported report history type")
        super().__init__()
        self.runtime, self.brief, self.history = runtime, brief, service
        self.kind = kind
        self.label = "briefing" if kind == "briefing" else "research report"
        self.records = {}
        layout = QVBoxLayout(self)
        self.status = QLabel(f"{self.label.capitalize()} history · only explicitly saved reports are stored locally.")
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        actions = QHBoxLayout()
        for title, callback in ((f"Save current {self.label}", self.save), ("Load / refresh", self.refresh), ("Delete selected", self.remove)):
            button = QPushButton(title)
            button.clicked.connect(callback)
            actions.addWidget(button)
        layout.addLayout(actions)
        self.rows = QListWidget()
        self.rows.setAccessibleName(f"Saved {self.label}s")
        self.rows.currentItemChanged.connect(self.select)
        layout.addWidget(self.rows)
        self.text = QPlainTextEdit()
        self.text.setReadOnly(True)
        self.text.setAccessibleName("Saved report content")
        layout.addWidget(self.text, 1)

    def service(self):
        if self.history is None:
            self.history = BriefingHistory(self.runtime.config.root / f"{self.kind}.db", Credentials(), self.kind)
        return self.history

    def save(self):
        text = self.brief()
        if not text.strip():
            self.status.setText(f"Generate a {self.label} first.")
            return
        if QMessageBox.question(self, "Save report", "Save this report, including any personal information it contains, to encrypted local history?") != QMessageBox.StandardButton.Yes:
            return
        try:
            self.service().save(text)
            self.refresh()
            self.status.setText(f"{self.label.capitalize()} saved locally.")
        except Exception:
            self.status.setText("Unable to archive report securely (maximum 20,000 characters).")

    def refresh(self):
        try:
            rows = self.service().list()
        except Exception:
            self.status.setText("Encrypted report history unavailable.")
            return
        self.records = {r["id"]: r for r in rows}
        self.rows.clear()
        self.text.clear()
        for row in rows:
            item = QListWidgetItem(datetime.fromisoformat(row["title"]).astimezone().strftime("%d %b %Y · %H:%M:%S"))
            item.setData(Qt.ItemDataRole.UserRole, row["id"])
            self.rows.addItem(item)
        self.status.setText(f"{len(rows)} saved {self.label}(s).")

    def select(self, current, previous=None):
        self.text.setPlainText(self.records[current.data(Qt.ItemDataRole.UserRole)]["content"] if current else "")

    def remove(self):
        item = self.rows.currentItem()
        if item and QMessageBox.question(self, "Delete report", "Delete the selected saved report?") == QMessageBox.StandardButton.Yes:
            try:
                self.service().remove(item.data(Qt.ItemDataRole.UserRole))
                self.refresh()
            except Exception:
                self.status.setText("Could not delete briefing.")
