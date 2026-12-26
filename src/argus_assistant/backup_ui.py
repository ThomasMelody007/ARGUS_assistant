from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QWidget,QVBoxLayout,QLabel,QPushButton,QFileDialog,QMessageBox,QInputDialog
from .backup import create_backup, verify_backup, restore_to_new_folder

class BackupPage(QWidget):
    def __init__(self,runtime):
        super().__init__()
        self.runtime=runtime
        self.future=None
        self.operation="backup"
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
        self.restore_button=QPushButton("Extract verified recovery to new folder")
        self.restore_button.clicked.connect(self.restore)
        layout.addWidget(self.restore_button)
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
        self.operation="backup"
        self.restore_button.setEnabled(False)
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
            self.operation="verify"
            self.restore_button.setEnabled(False)
            self.info.setText("Checking archive structure and database consistency…")
            self.future=self.runtime.tasks.submit(verify_backup,path)
            self.timer.start()

    def restore(self):
        if self.future is not None:
            return
        path,_=QFileDialog.getOpenFileName(self,"Select your ARGUS backup","","ZIP (*.zip)")
        if not path:
            return
        parent=QFileDialog.getExistingDirectory(self,"Choose recovery parent folder")
        if not parent:
            return
        name,ok=QInputDialog.getText(self,"New recovery folder","Folder name")
        if not ok or not name.strip():
            return
        if QMessageBox.question(self,"Approve recovery extraction","Verify and extract database copies into a new folder? This does not replace active ARGUS data, and original credential keys are still required.")!=QMessageBox.StandardButton.Yes:
            return
        self.operation="restore"
        for button in (self.button,self.verify_button,self.restore_button):
            button.setEnabled(False)
        self.info.setText("Verifying backup and extracting recovery copies…")
        self.future=self.runtime.tasks.submit(restore_to_new_folder,path,parent,name,True)
        self.timer.start()

    def poll(self):
        if self.future is None or not self.future.done():
            return
        try:
            count=self.future.result()
            if self.operation=="restore":
                self.info.setText(f"Extracted {count} verified database(s) into new recovery folder. Active workspace unchanged; keys not verified.")
            elif self.operation=="verify":
                self.info.setText(f"Verified {count} database(s). No files restored; encryption keys are not verified.")
            else:
                self.info.setText(f"Backup created with {count} database(s). Keep it private; original vault keys are required for recovery.")
        except Exception:
            if self.operation=="restore":
                self.info.setText("Recovery extraction failed. No existing files overwritten; inspect any newly created partial folder.")
            elif self.operation=="verify":
                self.info.setText("Backup verification failed. Archive may be damaged or unsupported.")
            else:
                self.info.setText("Backup failed. Select a new, writable ZIP file. Existing backups are not overwritten.")
        self.future=None
        self.timer.stop()
        self.button.setEnabled(True)
        self.verify_button.setEnabled(True)
        self.restore_button.setEnabled(True)
