from PySide6.QtCore import QTimer,Qt
from PySide6.QtWidgets import QDialog,QVBoxLayout,QLabel,QLineEdit,QPushButton,QInputDialog,QMessageBox
from .privacy_lock import PrivacyLock
from .security import Credentials

def configure_pin(parent,config):
    try:
        lock=PrivacyLock(Credentials())
        current=None
        if lock.configured():
            current,ok=QInputDialog.getText(parent,"Current privacy PIN","Current PIN:",QLineEdit.EchoMode.Password)
            if not ok:
                return False
        pin,ok=QInputDialog.getText(parent,"Workspace privacy PIN","New PIN (6–32 digits):",QLineEdit.EchoMode.Password)
        if not ok:
            return False
        confirm,ok=QInputDialog.getText(parent,"Confirm privacy PIN","Repeat PIN:",QLineEdit.EchoMode.Password)
        if not ok or confirm!=pin:
            return False
        lock.set_pin(pin,current)
        config.set_privacy_lock_enabled(True)
        QMessageBox.information(parent,"Privacy PIN enabled","ARGUS will lock on startup. This hides the workspace, not an OS security boundary. Keep the PIN safe.")
        return True
    except Exception:
        QMessageBox.warning(parent,"Privacy PIN unavailable","PIN could not be configured securely. Check the current PIN and Windows credential vault.")
        return False

def disable_pin(parent,config):
    pin,ok=QInputDialog.getText(parent,"Disable privacy PIN","Current PIN:",QLineEdit.EchoMode.Password)
    if not ok:
        return False
    try:
        PrivacyLock(Credentials()).disable(pin)
        config.set_privacy_lock_enabled(False)
        return True
    except Exception:
        QMessageBox.warning(parent,"Privacy PIN","PIN could not be verified.")
        return False

class LockDialog(QDialog):
    def __init__(self,parent,vault_factory=Credentials):
        super().__init__(parent)
        self.vault_factory=vault_factory
        self.setWindowTitle("ARGUS · Workspace locked")
        self.setWindowModality(Qt.WindowModality.ApplicationModal)
        self.setWindowFlag(Qt.WindowType.WindowCloseButtonHint,False)
        self.setMinimumWidth(360)
        layout=QVBoxLayout(self)
        self.status=QLabel("Enter your local privacy PIN to show the workspace.")
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        self.pin=QLineEdit()
        self.pin.setEchoMode(QLineEdit.EchoMode.Password)
        self.pin.setPlaceholderText("Privacy PIN")
        self.pin.returnPressed.connect(self.unlock)
        layout.addWidget(self.pin)
        self.button=QPushButton("Unlock")
        self.button.clicked.connect(self.unlock)
        layout.addWidget(self.button)
        self.exit_button=QPushButton("Exit ARGUS")
        self.exit_button.clicked.connect(parent.close)
        layout.addWidget(self.exit_button)
        self.attempts=0

    def reject(self):
        # Escape or closing the dialog must not show the workspace.
        pass

    def unlock(self):
        if not self.button.isEnabled():
            return
        try:
            ok=PrivacyLock(self.vault_factory()).verify(self.pin.text())
        except Exception:
            ok=False
        self.pin.clear()
        if ok:
            self.attempts=0
            self.accept()
            return
        self.attempts+=1
        self.button.setEnabled(False)
        self.status.setText("PIN not verified. Wait before another attempt.")
        QTimer.singleShot(min(30000,1000*2**min(self.attempts,5)),self.enable)

    def enable(self):
        self.button.setEnabled(True)
        self.status.setText("Enter your local privacy PIN.")
