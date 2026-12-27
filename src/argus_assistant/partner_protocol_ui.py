from PySide6.QtCore import QTimer,Qt
from PySide6.QtWidgets import QDialog,QLabel,QLineEdit,QMessageBox,QPlainTextEdit,QPushButton,QSpinBox,QVBoxLayout
from .partner_protocol import PartnerClient,secret_key
from .integrations import describe


class PartnerConnectionDialog(QDialog):
    def __init__(self,runtime,application,parent=None,client=None):
        super().__init__(parent)
        self.runtime,self.application,self.client=runtime,application,client or PartnerClient()
        self.future=self.snapshot=None
        self.setWindowTitle(f"ARGUS · {application} local protocol")
        self.resize(630,420)
        layout=QVBoxLayout(self)
        self.status=QLabel("Connect only to a running partner adapter on 127.0.0.1. The peer must implement the documented signed snapshot protocol. No existing application is assumed to implement it.")
        self.status.setWordWrap(True)
        self.status.setTextFormat(Qt.TextFormat.PlainText)
        layout.addWidget(self.status)
        self.port=QSpinBox()
        self.port.setRange(1024,65535)
        self.port.setValue(8765)
        self.port.setPrefix("Local port ")
        layout.addWidget(self.port)
        self.key=QLineEdit()
        self.key.setEchoMode(QLineEdit.EchoMode.Password)
        self.key.setPlaceholderText("Shared 64-hex-character protocol key")
        self.key.setMaxLength(64)
        layout.addWidget(self.key)
        self.fetch=QPushButton("Approve signed snapshot request")
        self.fetch.clicked.connect(self.collect)
        layout.addWidget(self.fetch)
        self.preview=QPlainTextEdit()
        self.preview.setReadOnly(True)
        layout.addWidget(self.preview,1)
        self.use=QPushButton("Use reviewed snapshot")
        self.use.setEnabled(False)
        self.use.clicked.connect(self.accept)
        layout.addWidget(self.use)
        self.timer=QTimer(self)
        self.timer.setInterval(200)
        self.timer.timeout.connect(self.poll)

    def collect(self):
        if self.future is not None:return
        key=self.key.text()
        try:secret_key(key)
        except ValueError as exc:self.status.setText(str(exc));return
        port=self.port.value()
        if QMessageBox.question(self,"Approve local partner request",f"Request one signed {self.application} snapshot from 127.0.0.1:{port}? No protocol key is transmitted or saved.",QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No,QMessageBox.StandardButton.No)!=QMessageBox.StandardButton.Yes:return
        self.key.clear()
        self.snapshot=None
        self.preview.clear()
        self.fetch.setEnabled(False)
        self.use.setEnabled(False)
        self.status.setText("Requesting and authenticating local snapshot…")
        self.future=self.runtime.tasks.submit(self.client.fetch,port,self.application,key,approved=True)
        self.timer.start()

    def poll(self):
        if self.future is None or not self.future.done():return
        try:
            self.snapshot=self.future.result()
            self.preview.setPlainText(describe(self.snapshot))
            self.status.setText("Shared-key response verified. Check source time and metrics; this does not prove live telemetry.")
            self.use.setEnabled(True)
        except Exception:
            self.status.setText("Local partner unavailable, invalid or authentication failed. No metrics inferred.")
        self.future=None
        self.timer.stop()
        self.fetch.setEnabled(True)

    def done(self,result):
        self.key.clear()
        self.timer.stop()
        super().done(result)
