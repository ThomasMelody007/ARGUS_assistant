from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QWidget,QVBoxLayout,QLabel,QPushButton,QFileDialog,QMessageBox
from .backup import create_backup

class BackupPage(QWidget):
    def __init__(self,runtime):
        super().__init__()
        self.runtime=runtime
        self.future=None
        layout=QVBoxLayout(self)
        self.info=QLabel("Export a local database backup. The ZIP is not encrypted as a whole and excludes vault keys. Recovery requires the original Windows account and keys.")
        self.info.setWordWrap(True)
        layout.addWidget(self.info)
        self.button=QPushButton("Create database backup")
        self.button.clicked.connect(self.start)
        layout.addWidget(self.button)
        self.timer=QTimer(self)
        self.timer.timeout.connect(self.poll)
        self.timer.start(500)

    def start(self):
        if self.future is not None:
            return
        if QMessageBox.question(self,"Confirm private backup","Create a private backup on a location you control? Credential Manager keys are not exported.")!=QMessageBox.StandardButton.Yes:
            return
        path,_=QFileDialog.getSaveFileName(self,"New local backup","ARGUS-backup.zip","ZIP (*.zip)")
        if not path:
            return
        self.button.setEnabled(False)
        self.info.setText("Copying databases…")
        self.future=self.runtime.tasks.submit(create_backup,self.runtime.config.root,path)

    def poll(self):
        if self.future is None or not self.future.done():
            return
        try:
            count=self.future.result()
            self.info.setText(f"Backup created with {count} database(s). Keep it private; original vault keys are required for recovery.")
        except Exception:
            self.info.setText("Backup failed. Select a new, writable ZIP file. Existing backups are not overwritten.")
        self.future=None
        self.button.setEnabled(True)
