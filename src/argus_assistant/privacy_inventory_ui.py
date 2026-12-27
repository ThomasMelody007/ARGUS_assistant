"""Explicit inspection and deletion of known local personal record stores."""
from PySide6.QtCore import Qt,QTimer
from PySide6.QtWidgets import (QDialog,QVBoxLayout,QLabel,QPushButton,QListWidget,
                               QMessageBox,QInputDialog)
from .privacy_inventory import inventory,erase_records

class PrivacyInventoryDialog(QDialog):
    def __init__(self,runtime,parent=None):
        super().__init__(parent)
        self.runtime=runtime
        self.future=None
        self.operation="inventory"
        self.results=()
        self.setWindowTitle("ARGUS · Personal data inventory")
        self.resize(720,550)
        layout=QVBoxLayout(self)
        self.status=QLabel("Review saved encrypted record counts and derived caches. No plaintext, vault keys or external requests. Settings and public observations are excluded.")
        self.status.setWordWrap(True)
        self.status.setTextFormat(Qt.TextFormat.PlainText)
        layout.addWidget(self.status)
        self.refresh=QPushButton("Inspect local saved record stores")
        self.refresh.clicked.connect(self.load)
        layout.addWidget(self.refresh)
        self.rows=QListWidget()
        self.rows.currentRowChanged.connect(self.select)
        layout.addWidget(self.rows,1)
        self.erase=QPushButton("Review deletion of selected store")
        self.erase.setEnabled(False)
        self.erase.clicked.connect(self.delete)
        layout.addWidget(self.erase)
        self.timer=QTimer(self)
        self.timer.setInterval(200)
        self.timer.timeout.connect(self.poll)

    def select(self,index):
        if not hasattr(self,"erase"):return
        row=self.results[index][1] if 0<=index<len(self.results) else None
        self.erase.setEnabled(self.future is None and row is not None and bool(row.records or row.caches))

    def load(self):
        if self.future is not None:return
        self.operation="inventory"
        self.refresh.setEnabled(False)
        self.erase.setEnabled(False)
        self.status.setText("Inspecting saved-record counts…")
        self.future=self.runtime.tasks.submit(inventory,self.runtime.config.root)
        self.timer.start()

    def delete(self):
        index=self.rows.currentRow()
        if self.future is not None or not 0<=index<len(self.results):return
        review=self.results[index][1]
        if review is None or not (review.records or review.caches):return
        expected="ERASE "+review.database
        if QMessageBox.warning(self,"Review permanent local deletion",
            f"Remove {review.records} saved record(s) and {review.caches} derived cache row(s) from {review.database}? This is permanent logical deletion. Backups, vault keys, other stores and external data stay unchanged. Create a backup first if needed. Loaded views may need restarting.",
            QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No,QMessageBox.StandardButton.No)!=QMessageBox.StandardButton.Yes:return
        confirmation,ok=QInputDialog.getText(self,"Confirm deletion","Type exactly: "+expected)
        if not ok or confirmation!=expected:
            self.status.setText("Deletion cancelled; records unchanged.")
            return
        self.operation="erase"
        self.refresh.setEnabled(False)
        self.erase.setEnabled(False)
        self.future=self.runtime.tasks.submit(erase_records,self.runtime.config.root,review,confirmation,approved=True)
        self.timer.start()

    def poll(self):
        if self.future is None or not self.future.done():return
        future,self.future=self.future,None
        self.timer.stop()
        self.refresh.setEnabled(True)
        try:
            result=future.result()
            if self.operation=="erase":
                self.results=()
                self.rows.clear()
                self.status.setText(f"Deleted {result[0]} saved record(s) and {result[1]} cached row(s). Restart ARGUS to clear loaded views, then inspect again. Not a forensic secure wipe.")
                return
            self.results=result
            self.rows.clear()
            for name,row,status in result:
                self.rows.addItem(f"{name} · {row.records} records · {row.caches} cache rows" if row is not None else f"{name} · {status}")
            self.status.setText("Inventory ready. Select one store to review deletion. Refuses if records changed after the review.")
        except Exception:
            self.results=()
            self.rows.clear()
            self.status.setText("Operation refused or unavailable. Refresh inventory before retrying.")
        self.select(self.rows.currentRow())

    def reject(self):
        if self.future is not None and self.operation=="erase":
            self.status.setText("Wait for the approved database transaction to finish.")
            return
        self.timer.stop()
        super().reject()
