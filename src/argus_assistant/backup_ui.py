from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QWidget,QVBoxLayout,QLabel,QPushButton,QFileDialog,QMessageBox
from .backup import create_backup, verify_backup

class BackupPage(QWidget):
    def __init__(self,runtime):
        super().__init__()
        self.runtime=runtime
        self.future=None
        self.verifying=False
        layout=QVBoxLayout(self)
        self.info=QLabel("Export a local database backup. The ZIP is not encrypted as a whole and excludes vault keys. Recovery requires the original Windows account and keys.")
        self.info.setWordWrap(True)
        layout.addWidget(self.info)
        self.button=QPushButton("Create database backup")
        self.button.clicked.connect(self.start)
        layout.addWidget(self.button)
        self.verify_button=QPushButton("Verify existing backup")
        self.verify_button.clicked.connect(self.verify)
        layout.addWidget(self.verify_button)
        self.timer=QTimer(self)
        self.timer.timeout.connect(self.poll)
        self.timer.setInterval(500)

    def start(self):
        if self.future is not None:
            return
        if QMessageBox.question(self,"Confirm private backup","Create a private backup on a location you control? Credential Manager keys are not exported.")!=QMessageBox.StandardButton.Yes:
            return
        path,_=QFileDialog.getSaveFileName(self,"New local backup","ARGUS-backup.zip","ZIP (*.zip)")
        if not path:
            return
        self.button.setEnabled(False)
        self.verify_button.setEnabled(False)
        self.verifying=False
        self.info.setText("Copying databases…")
        self.future=self.runtime.tasks.submit(create_backup,self.runtime.config.root,path)
        self.timer.start()

    def verify(self):
        if self.future is not None:
            return
        path,_=QFileDialog.getOpenFileName(self,"Select your ARGUS backup","","ZIP (*.zip)")
        if path:
            self.button.setEnabled(False)
            self.verify_button.setEnabled(False)
            self.verifying=True
            self.info.setText("Checking archive structure and database consistency…")
            self.future=self.runtime.tasks.submit(verify_backup,path)
            self.timer.start()

    def poll(self):
        if self.future is None or not self.future.done():
            return
        try:
            count=self.future.result()
            self.info.setText(f"Verified {count} database(s). No files restored; encryption keys are not verified." if self.verifying else f"Backup created with {count} database(s). Keep it private; original vault keys are required for recovery.")
        except Exception:
            self.info.setText("Backup verification failed. Archive may be damaged or unsupported." if self.verifying else "Backup failed. Select a new, writable ZIP file. Existing backups are not overwritten.")
        self.future=None
        self.timer.stop()
        self.button.setEnabled(True)
        self.verify_button.setEnabled(True)
