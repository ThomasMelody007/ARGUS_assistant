from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QWidget,QVBoxLayout,QLabel,QPushButton,QFileDialog,QMessageBox,QInputDialog,QLineEdit,QDialog,QPlainTextEdit
from .backup import create_backup, verify_backup, restore_to_new_folder
from .encrypted_backup import create_encrypted_backup,verify_encrypted_backup,restore_encrypted_backup

class BackupPage(QWidget):
    def __init__(self,runtime):
        super().__init__()
        self.runtime=runtime
        self.future=None
        self.operation="backup"
        layout=QVBoxLayout(self)
        self.info=QLabel("Export a local database backup. Choose a password-encrypted backup for outer archive protection; ordinary ZIP is not encrypted as a whole. Both exclude vault keys; recovery requires the original Windows account and keys.")
        self.info.setWordWrap(True)
        layout.addWidget(self.info)
        self.button=QPushButton("Create database backup")
        self.button.clicked.connect(self.start)
        layout.addWidget(self.button)
        self.encrypted_button=QPushButton("Create password-encrypted backup")
        self.encrypted_button.clicked.connect(self.start_encrypted)
        layout.addWidget(self.encrypted_button)
        self.verify_button=QPushButton("Verify existing backup")
        self.verify_button.clicked.connect(self.verify)
        layout.addWidget(self.verify_button)
        self.audit_button=QPushButton("Check backup against original vault keys")
        self.audit_button.clicked.connect(self.audit)
        layout.addWidget(self.audit_button)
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
        self.encrypted_button.setEnabled(False)
        self.audit_button.setEnabled(False)
        self.verify_button.setEnabled(False)
        self.operation="backup"
        self.restore_button.setEnabled(False)
        self.info.setText("Copying databases…")
        self.future=self.runtime.tasks.submit(create_backup,self.runtime.config.root,path)
        self.timer.start()

    def passphrase(self,confirm=False):
        password,ok=QInputDialog.getText(self,"Backup passphrase","Passphrase (12–256 characters)",QLineEdit.EchoMode.Password)
        if not ok:return None
        if not 12<=len(password)<=256:
            self.info.setText("Use a passphrase of 12–256 characters.")
            return None
        if confirm:
            again,ok=QInputDialog.getText(self,"Confirm passphrase","Repeat backup passphrase",QLineEdit.EchoMode.Password)
            if not ok or again!=password:
                self.info.setText("Passphrases did not match. No backup created.")
                return None
        return password

    def start_encrypted(self):
        if self.future is not None:return
        path,_=QFileDialog.getSaveFileName(self,"New encrypted backup","ARGUS.argusbackup","Encrypted backup (*.argusbackup)")
        if not path:return
        password=self.passphrase(confirm=True)
        if password is None:return
        self.operation="encrypted"
        for button in (self.button,self.encrypted_button,self.verify_button,self.restore_button,self.audit_button):button.setEnabled(False)
        self.info.setText("Creating password-encrypted backup… Original vault keys remain required.")
        self.future=self.runtime.tasks.submit(create_encrypted_backup,self.runtime.config.root,path,password)
        self.timer.start()

    def verify(self):
        if self.future is not None:return
        path,_=QFileDialog.getOpenFileName(self,"Select your ARGUS backup","","Backups (*.zip *.argusbackup)")
        if not path:return
        encrypted=path.lower().endswith(".argusbackup")
        password=self.passphrase() if encrypted else None
        if encrypted and password is None:return
        for button in (self.button,self.encrypted_button,self.verify_button,self.restore_button,self.audit_button):button.setEnabled(False)
        self.operation="verify"
        self.info.setText("Checking authentication where applicable, archive structure and database consistency…")
        self.future=self.runtime.tasks.submit(verify_encrypted_backup,path,password) if encrypted else self.runtime.tasks.submit(verify_backup,path)
        self.timer.start()

    def audit(self):
        if self.future is not None:return
        path,_=QFileDialog.getOpenFileName(self,"Select your ARGUS backup","","Backups (*.zip *.argusbackup)")
        if not path:return
        encrypted=path.lower().endswith(".argusbackup")
        password=self.passphrase() if encrypted else None
        if encrypted and password is None:return
        if QMessageBox.question(self,"Approve vault compatibility check",
            "Read the selected backup and existing local ARGUS vault keys to authenticate protected records? No plaintext, key or record content is displayed or exported. No active data is replaced.",
            QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No,QMessageBox.StandardButton.No)!=QMessageBox.StandardButton.Yes:return
        self.operation="audit"
        for button in (self.button,self.encrypted_button,self.verify_button,self.restore_button,self.audit_button):button.setEnabled(False)
        self.info.setText("Checking archive authentication against existing local keys…")
        def work():
            from .security import Credentials
            from .recovery_audit import audit_recovery
            return audit_recovery(path,Credentials(),approved=True,password=password)
        self.future=self.runtime.tasks.submit(work)
        self.timer.start()

    def show_audit(self,results):
        dialog=QDialog(self)
        dialog.setWindowTitle("ARGUS · Backup key compatibility")
        dialog.resize(640,440)
        layout=QVBoxLayout(dialog)
        note=QLabel("Authentication checks existing archived ciphertext only. This is not an active restore, a schema migration, a complete recovery guarantee or an export of keys.")
        note.setWordWrap(True)
        layout.addWidget(note)
        output=QPlainTextEdit()
        output.setReadOnly(True)
        output.setPlainText("\n".join(f"{row.database}: {row.status} · {row.authenticated} authenticated" for row in results))
        layout.addWidget(output,1)
        close=QPushButton("Close")
        close.clicked.connect(dialog.accept)
        layout.addWidget(close)
        dialog.exec()
        dialog.deleteLater()

    def restore(self):
        if self.future is not None:
            return
        path,_=QFileDialog.getOpenFileName(self,"Select your ARGUS backup","","Backups (*.zip *.argusbackup)")
        if not path:
            return
        encrypted=path.lower().endswith(".argusbackup")
        password=self.passphrase() if encrypted else None
        if encrypted and password is None:return
        parent=QFileDialog.getExistingDirectory(self,"Choose recovery parent folder")
        if not parent:
            return
        name,ok=QInputDialog.getText(self,"New recovery folder","Folder name")
        if not ok or not name.strip():
            return
        if QMessageBox.question(self,"Approve recovery extraction","Verify and extract database copies into a new folder? This does not replace active ARGUS data, and original credential keys are still required.")!=QMessageBox.StandardButton.Yes:
            return
        self.operation="restore"
        for button in (self.button,self.encrypted_button,self.verify_button,self.restore_button,self.audit_button):
            button.setEnabled(False)
        self.info.setText("Verifying backup and extracting recovery copies…")
        self.future=self.runtime.tasks.submit(restore_encrypted_backup,path,password,parent,name,True) if encrypted else self.runtime.tasks.submit(restore_to_new_folder,path,parent,name,True)
        self.timer.start()

    def poll(self):
        if self.future is None or not self.future.done():
            return
        self.timer.stop()
        try:
            count=self.future.result()
            if self.operation=="audit":
                self.info.setText("Backup key compatibility check completed; review each result.")
                self.show_audit(count)
            elif self.operation=="encrypted":
                self.info.setText(f"Encrypted backup created with {count} database(s). Keep passphrase and original vault keys safe.")
            elif self.operation=="restore":
                self.info.setText(f"Extracted {count} verified database(s) into new recovery folder. Active workspace unchanged; keys not verified.")
            elif self.operation=="verify":
                self.info.setText(f"Verified {count} database(s). No files restored; encryption keys are not verified.")
            else:
                self.info.setText(f"Backup created with {count} database(s). Keep it private; original vault keys are required for recovery.")
        except Exception:
            if self.operation=="restore":
                self.info.setText("Recovery extraction failed. No existing files overwritten; inspect any newly created partial folder.")
            elif self.operation in ("verify","audit"):
                self.info.setText("Backup verification failed. Archive may be damaged, unsupported or the passphrase incorrect.")
            else:
                self.info.setText("Backup failed. Select a new, writable ZIP file. Existing backups are not overwritten.")
        self.future=None
        self.timer.stop()
        self.button.setEnabled(True)
        self.encrypted_button.setEnabled(True)
        self.audit_button.setEnabled(True)
        self.verify_button.setEnabled(True)
        self.restore_button.setEnabled(True)
