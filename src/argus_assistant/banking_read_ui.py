"""Manually authorised transient bank balance preview; no ledger mutation."""
import time
from PySide6.QtCore import QTimer,Qt
from PySide6.QtWidgets import (QDialog,QVBoxLayout,QLabel,QLineEdit,QComboBox,
                               QCheckBox,QPushButton,QPlainTextEdit,QMessageBox)
from .banking_read import BankBalanceClient,BankUnavailable

class BankingPreviewDialog(QDialog):
    def __init__(self,runtime,parent=None,client=None):
        super().__init__(parent)
        self.runtime=runtime
        self.client=client or BankBalanceClient()
        self.future=self.last_request=None
        self.setWindowTitle("ARGUS · Authorised bank balance preview")
        self.resize(630,500)
        layout=QVBoxLayout(self)
        self.status=QLabel("Optional TrueLayer Data v3 read-only preview. Requires your own already authorised Data connection, account ID and short-lived data-scoped client token. No bank login, payments, automatic sync or storage. Sandbox is selected by default.")
        self.status.setWordWrap(True)
        self.status.setTextFormat(Qt.TextFormat.PlainText)
        layout.addWidget(self.status)
        self.environment=QComboBox()
        self.environment.addItem("Sandbox (test data)","sandbox")
        self.environment.addItem("Production (authorised real data)","production")
        layout.addWidget(self.environment)
        self.fields=[]
        for hint in ("Short-lived Data v3 bearer token","Authorised Connection-Id","Connected account ID"):
            field=QLineEdit()
            field.setEchoMode(QLineEdit.EchoMode.Password)
            field.setPlaceholderText(hint)
            field.setAccessibleName(hint)
            field.setMaxLength(8192 if not self.fields else 200)
            self.fields.append(field)
            layout.addWidget(field)
        self.consent=QCheckBox("I am authorised to access this account and token")
        layout.addWidget(self.consent)
        self.fetch=QPushButton("Approve one balance request")
        self.fetch.clicked.connect(self.collect)
        layout.addWidget(self.fetch)
        self.output=QPlainTextEdit()
        self.output.setReadOnly(True)
        layout.addWidget(self.output,1)
        self.timer=QTimer(self)
        self.timer.setInterval(200)
        self.timer.timeout.connect(self.poll)

    def collect(self):
        if self.future is not None:return
        if not self.runtime.config.external_allowed():
            self.status.setText("External connections disabled in Settings.")
            return
        if not self.consent.isChecked() or not all(f.text().strip() for f in self.fields):
            self.status.setText("Enter authorised connection details and confirm access.")
            return
        if self.last_request is not None and time.monotonic()-self.last_request<60:
            self.status.setText("Allow 60 seconds between requests. Provider limits may be stricter.")
            return
        environment=self.environment.currentData()
        if QMessageBox.question(self,"Approve bank data request",f"Send these credentials only to the official TrueLayer {environment} Data v3 balance endpoint? This is one read-only request. Nothing is stored or imported.",
              QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No,QMessageBox.StandardButton.No)!=QMessageBox.StandardButton.Yes:return
        if not self.runtime.config.external_allowed():return
        token,connection,account=(f.text().strip() for f in self.fields)
        self.last_request=time.monotonic()
        self.output.clear()
        self.fetch.setEnabled(False)
        self.environment.setEnabled(False)
        self.consent.setChecked(False)
        for f in self.fields:f.clear()
        self.status.setText("Requesting selected balance…")
        self.future=self.runtime.tasks.submit(self.client.fetch,environment,token,connection,account,approved=True)
        self.timer.start()

    def poll(self):
        if self.future is None or not self.future.done():return
        future,self.future=self.future,None
        self.timer.stop()
        self.fetch.setEnabled(True)
        self.environment.setEnabled(True)
        try:
            row=future.result()
            lines=[f"Environment: {row.environment}","Provider-reported current balance: "+f"{row.currency} {row.current:,.2f}",
                   "Available balance (can include overdraft): "+(f"{row.currency} {row.available:,.2f}" if row.available is not None else "Not reported"),
                   "Overdraft facility: "+(f"{row.currency} {row.overdraft:,.2f}" if row.overdraft is not None else "Not reported"),
                   f"Retrieved (UTC): {row.retrieved_at}","Provider observation timestamp not supplied. Not a live or reconciled ledger balance."]
            self.output.setPlainText("\n".join(lines))
            self.status.setText("Read-only preview ready. No data was saved or imported.")
        except BankUnavailable as exc:
            self.status.setText(str(exc))
        except Exception:
            self.status.setText("Balance unavailable. Check authorised credentials and provider access.")

    def done(self,result):
        self.timer.stop()
        self.output.clear()
        for field in self.fields:field.clear()
        super().done(result)
